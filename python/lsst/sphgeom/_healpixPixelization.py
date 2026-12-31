# This file is part of sphgeom.
#
# Developed for the LSST Data Management System.
# This product includes software developed by the LSST Project
# (http://www.lsst.org).
# See the COPYRIGHT file at the top-level directory of this distribution
# for details of code ownership.
#
# This software is dual licensed under the GNU General Public License and also
# under a 3-clause BSD license. Recipients may choose which of these licenses
# to use; please see the files gpl-3.0.txt and/or bsd_license.txt,
# respectively.  If you choose the GPL option then the following text applies
# (but note that there is still no warranty even if you opt for BSD instead):
#
# This program is free software: you can redistribute it and/or modify
# it under the terms of the GNU General Public License as published by
# the Free Software Foundation, either version 3 of the License, or
# (at your option) any later version.
#
# This program is distributed in the hope that it will be useful,
# but WITHOUT ANY WARRANTY; without even the implied warranty of
# MERCHANTABILITY or FITNESS FOR A PARTICULAR PURPOSE.  See the
# GNU General Public License for more details.
#
# You should have received a copy of the GNU General Public License
# along with this program.  If not, see <http://www.gnu.org/licenses/>.
__all__ = ["HealpixPixelization"]

import hpgeom as hpg
import numpy as np

from ._sphgeom import Box, Circle, ConvexPolygon, Ellipse, LonLat, RangeSet, Region, UnitVector3d
from .pixelization_abc import PixelizationABC


class HealpixPixelization(PixelizationABC):
    """HEALPix pixelization class.

    Parameters
    ----------
    level : `int`
        Pixelization level.  HEALPix nside = 2**level
    """

    MAX_LEVEL = 17

    def __init__(self, level: int):
        if level < 0:
            raise ValueError("HealPix level must be >= 0.")

        self._level = level
        self._nside = 2**level

        self._npix = hpg.nside_to_npixel(self._nside)

        # Values used to do pixel/region intersections
        self._bit_shift = 8
        self._nside_highres = self._nside * (2 ** (self._bit_shift // 2))

    @property
    def nside(self) -> int:
        return self._nside

    def getLevel(self) -> int:
        return self._level

    level = property(getLevel)

    def universe(self) -> RangeSet:
        return RangeSet(0, self._npix)

    def pixel(self, i: int) -> Region:
        # This is arbitrarily returning 4 points on a side
        # to approximate the pixel shape.
        varr = hpg.angle_to_vector(*hpg.boundaries(self._nside, i, step=4))
        return ConvexPolygon([UnitVector3d(*c) for c in varr])

    def index(self, v: UnitVector3d) -> int:
        return hpg.vector_to_pixel(self._nside, v.x(), v.y(), v.z())

    def toString(self, i: int) -> str:
        return str(i)

    def envelope(self, region: Region, maxRanges: int = 0) -> RangeSet:
        if maxRanges > 0:
            # If this is important, the rangeset can be consolidated.
            raise NotImplementedError("HealpixPixelization: maxRanges not implemented")
        if isinstance(region, Box):
            inside, edge = self._divide_box(region, self._level + self._bit_shift // 2)
            return inside | RangeSet(np.unique(np.right_shift(edge, self._bit_shift)))

        pixels_highres = self._interior_pixels_from_region(self._nside_highres, region)

        # Dilate the high resolution pixels by one to ensure that the full
        # region is completely covered at high resolution.
        neighbors = hpg.neighbors(self._nside_highres, pixels_highres).ravel()
        # Shift back to the original resolution and uniquify
        pixels = np.unique(np.right_shift(neighbors[neighbors >= 0], self._bit_shift))

        return RangeSet(pixels)

    def interior(self, region: Region, maxRanges: int = 0) -> RangeSet:
        if maxRanges > 0:
            # If this is important, the rangeset can be consolidated.
            raise NotImplementedError("HealpixPixelization: maxRanges not implemented")
        inside = RangeSet()
        if isinstance(region, Box):
            inside, pixels = self._divide_box(region, self._level)
        else:
            pixels = self._interior_pixels_from_region(self._nside, region)

        # Check that the corners of the pixels are entirely enclosed in
        # the region

        # Returns arrays [npixels, ncorners], where ncorners is 4.
        corners_lon, corners_lat = hpg.boundaries(self._nside, pixels, step=1, degrees=False)

        corners_int = region.contains(corners_lon.ravel(), corners_lat.ravel()).reshape((len(pixels), 4))
        interior = np.sum(corners_int, axis=1) == 4
        pixels = pixels[interior]

        return inside | RangeSet(pixels)

    def _divide_box(self, box: Box, level: int) -> tuple[RangeSet, np.ndarray]:
        """Find the pixels inside a box and the smaller pixels at its edge.

        Only pixels that may cross the edge of the box are divided, so the
        memory needed depends on the length of the edge and not on the area
        of the box.

        Parameters
        ----------
        box : `lsst.sphgeom.Box`
            Region to find pixels for.
        level : `int`
            Level of the pixels at the edge. Can not be less than the level of
            this pixelization.

        Returns
        -------
        inside : `lsst.sphgeom.RangeSet`
            Pixels of this pixelization that are inside the box.
        edge : `np.ndarray`
            Pixels at the given level, in nest ordering, that are not part of
            ``inside`` and may intersect the box.
        """
        lon = box.getLon()
        lat_min = box.getLat().getA().asRadians()
        lat_max = box.getLat().getB().asRadians()
        half_width = 0.5 * lon.getSize().asRadians()

        inside = RangeSet()
        pixels = np.arange(hpg.nside_to_npixel(1))
        for order in range(level + 1):
            if order > 0:
                pixels = (4 * pixels[:, np.newaxis] + np.arange(4)).ravel()
            nside = 2**order
            pixel_lon, pixel_lat = hpg.pixel_to_angle(nside, pixels, degrees=False)

            # Use a circle around each pixel, a little larger than needed to
            # allow for rounding.
            radius = np.radians(hpg.max_pixel_radius(nside)) * (1 + 1e-9) + 1e-12
            intersects = (pixel_lat >= lat_min - radius) & (pixel_lat <= lat_max + radius)
            # A box that reaches a pole has no edge there.
            within = np.ones(len(pixels), dtype=bool)
            if lat_min > -0.5 * np.pi:
                within &= pixel_lat >= lat_min + radius
            if lat_max < 0.5 * np.pi:
                within &= pixel_lat <= lat_max - radius
            if not lon.isFull():
                # Half of the range of longitudes of the circle, which is
                # everything if it contains a pole.
                circle_width = np.full(len(pixels), np.pi)
                no_pole = np.abs(pixel_lat) + radius < 0.5 * np.pi
                circle_width[no_pole] = np.arcsin(np.sin(radius) / np.cos(pixel_lat[no_pole]))
                offset = np.abs(
                    np.remainder(pixel_lon - lon.getCenter().asRadians() + np.pi, 2 * np.pi) - np.pi
                )
                intersects &= offset <= half_width + circle_width
                within &= offset <= half_width - circle_width

            if order <= self._level:
                shift = 2 * (self._level - order)
                for begin, end in RangeSet(pixels[within]).ranges():
                    inside.insert(begin << shift, end << shift)
                intersects &= ~within
            pixels = pixels[intersects]

        return inside, pixels

    def _interior_pixels_from_region(self, nside: int, region: Region) -> np.ndarray:
        """Get interior pixels from a region.

        Parameters
        ----------
        nside : `int`
            Healpix nside to retrieve interior pixels.
        region : `lsst.sphgeom.Region`
            Sphgeom region to find interior pixels.

        Returns
        -------
        pixels : `np.ndarray`
            Array of pixels at resolution nside, nest ordering.
        """
        if isinstance(region, Circle):
            center = LonLat(region.getCenter())
            radius_rad = region.getOpeningAngle().asRadians()
            if radius_rad > 0:
                pixels = hpg.query_circle(
                    nside,
                    center.getLon().asRadians(),
                    center.getLat().asRadians(),
                    radius_rad,
                    degrees=False,
                    inclusive=True,
                )
            elif radius_rad == 0:
                pixels = hpg.angle_to_pixel(
                    nside,
                    center.getLon().asRadians(),
                    center.getLat().asRadians(),
                    degrees=False,
                )
            else:
                raise ValueError("Invalid circle radius.")
        elif isinstance(region, ConvexPolygon):
            vertices = np.array([[v.x(), v.y(), v.z()] for v in region.getVertices()])
            retry = False
            try:
                pixels = hpg.query_polygon_vec(nside, vertices, inclusive=True)
            except RuntimeError:
                # This happens if the polygon is determined to have a
                # degenerate corner (which can happen with rounding).
                # In this case, redo with a bounding circle.
                retry = True

            if retry:
                pixels = self._interior_pixels_from_region(nside, region.getBoundingCircle())
        elif isinstance(region, Ellipse):
            # hpgeom supports query_ellipse given center, alpha, beta,
            # and orientation. However, until we figure out how to get
            # the orientation out of the Ellipse region, we will use the
            # bounding circle as was done with healpy.
            _circle = region.getBoundingCircle()
            center = LonLat(_circle.getCenter())
            pixels = hpg.query_circle(
                nside,
                center.getLon().asRadians(),
                center.getLat().asRadians(),
                _circle.getOpeningAngle().asRadians(),
                degrees=False,
                inclusive=True,
            )
        else:
            raise ValueError("Invalid region.")

        return pixels  # type: ignore[possibly-undefined]

    def __eq__(self, other: object) -> bool:
        if isinstance(other, HealpixPixelization):
            return self._level == other._level
        return NotImplemented

    def __repr__(self) -> str:
        return f"HealpixPixelization({self._level})"

    def __reduce__(self) -> tuple:
        return (self.__class__, (self._level,))
