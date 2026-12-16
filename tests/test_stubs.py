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

"""Tests that the type stubs agree with the Python bindings.

Every call here is made at runtime and is also type-checked by mypy against
``__init__.pyi``, so this file must stay mypy clean.  ``assert_type`` checks
the type mypy infers and ``assertIsInstance`` checks the type the bindings
return.
"""

import math
import unittest
from typing import assert_type

import numpy as np
import numpy.typing as npt

from lsst.sphgeom import (
    Angle,
    AngleInterval,
    Box,
    Box3d,
    Chunker,
    Circle,
    ConvexPolygon,
    Ellipse,
    HtmPixelization,
    Interval1d,
    LonLat,
    Matrix3d,
    NormalizedAngle,
    NormalizedAngleInterval,
    RangeSet,
    Region,
    UnitVector3d,
    Vector3d,
    mortonIndex,
    mortonIndexInverse,
)


class AnyAngleTestCase(unittest.TestCase):
    """NormalizedAngle is implicitly convertible to Angle."""

    def setUp(self) -> None:
        self.angle = Angle.fromDegrees(1.0)
        self.normalized = NormalizedAngle.fromDegrees(10.0)
        self.center = UnitVector3d(LonLat.fromDegrees(0.0, 0.0))

    def test_operators(self) -> None:
        na = self.normalized
        self.assertIsInstance(assert_type(na - na, Angle), Angle)
        self.assertIsInstance(assert_type(na + self.angle, Angle), Angle)
        self.assertIsInstance(assert_type(self.angle + na, Angle), Angle)
        self.assertIsInstance(assert_type(self.angle - na, Angle), Angle)
        self.assertAlmostEqual(assert_type(na / na, float), 1.0)
        self.assertTrue(assert_type(na > self.angle, bool))
        self.assertTrue(assert_type(self.angle < na, bool))

    def test_arguments(self) -> None:
        na = self.normalized
        self.assertAlmostEqual(Angle(na).asDegrees(), 10.0)
        self.assertAlmostEqual(AngleInterval(na, na).getA().asDegrees(), 10.0)
        self.assertAlmostEqual(NormalizedAngleInterval(self.angle, na).getB().asDegrees(), 10.0)
        self.assertAlmostEqual(LonLat(na, na).getLat().asDegrees(), 10.0)
        self.assertAlmostEqual(LonLat(UnitVector3d(na, na)).getLat().asDegrees(), 10.0)
        self.assertAlmostEqual(Circle(self.center, na).getOpeningAngle().asDegrees(), 10.0)
        self.assertAlmostEqual(Circle(self.center).dilatedBy(na).getOpeningAngle().asDegrees(), 10.0)
        self.assertAlmostEqual(Ellipse(self.center, na).getAlpha().asDegrees(), 10.0)
        self.assertAlmostEqual(Box(LonLat(self.center), na, na).getWidth().asDegrees(), 20.0)
        self.assertAlmostEqual(Box(LonLat(self.center)).dilatedBy(na).getHeight().asDegrees(), 20.0)
        rotated = self.center.rotatedAround(UnitVector3d.Z(), na)
        self.assertAlmostEqual(LonLat(rotated).getLon().asDegrees(), 10.0)


class VectorizedContainsTestCase(unittest.TestCase):
    """The vectorized contains methods return a bool or a bool array."""

    def setUp(self) -> None:
        self.lon = np.radians([5.0, 50.0])
        self.lat = np.radians([5.0, 5.0])
        self.x = np.array([1.0, 0.0])
        self.y = np.array([0.0, 1.0])
        self.z = np.array([0.0, 0.0])

    def test_box(self) -> None:
        box = Box.fromDegrees(0.0, 0.0, 10.0, 10.0)
        inside = assert_type(box.contains(self.lon, self.lat), npt.NDArray[np.bool_])
        self.assertEqual(inside.tolist(), [True, False])
        self.assertIs(assert_type(box.contains(0.1, 0.1), bool), True)
        self.assertIs(assert_type(box.contains(np.float32(0.1), np.float64(0.1)), bool), True)
        inside = assert_type(box.contains(self.lon, 0.1), npt.NDArray[np.bool_])
        self.assertEqual(inside.tolist(), [True, False])
        inside = assert_type(box.contains(self.x, self.y, self.z), npt.NDArray[np.bool_])
        self.assertEqual(inside.tolist(), [True, False])
        self.assertIs(assert_type(box.contains(1.0, 0.0, 0.0), bool), True)

    def test_box3d(self) -> None:
        box = Box3d(Vector3d(1.0, 0.0, 0.0), 0.5, 0.5, 0.5)
        inside = assert_type(box.contains(self.x, self.y, self.z), npt.NDArray[np.bool_])
        self.assertEqual(inside.tolist(), [True, False])
        self.assertIs(assert_type(box.contains(1.0, 0.0, 0.0), bool), True)

    def test_circle(self) -> None:
        circle = Circle(UnitVector3d.X(), Angle.fromDegrees(10.0))
        inside = assert_type(circle.contains(self.lon, self.lat), npt.NDArray[np.bool_])
        self.assertEqual(inside.tolist(), [True, False])
        self.assertIs(assert_type(circle.contains(0.0, 0.0), bool), True)
        inside = assert_type(circle.contains(self.x, self.y, self.z), npt.NDArray[np.bool_])
        self.assertEqual(inside.tolist(), [True, False])
        self.assertIs(assert_type(circle.contains(1.0, 0.0, 0.0), bool), True)

    def test_convex_polygon(self) -> None:
        polygon = ConvexPolygon(
            [UnitVector3d(LonLat.fromDegrees(lon, lat)) for lon, lat in ((0, 0), (10, 0), (10, 10), (0, 10))]
        )
        inside = assert_type(polygon.contains(self.lon, self.lat), npt.NDArray[np.bool_])
        self.assertEqual(inside.tolist(), [True, False])
        self.assertIs(assert_type(polygon.contains(0.1, 0.1), bool), True)

    def test_region(self) -> None:
        region: Region = Circle(UnitVector3d.X(), Angle.fromDegrees(10.0))
        inside = assert_type(region.contains(self.lon, self.lat), npt.NDArray[np.bool_])
        self.assertEqual(inside.tolist(), [True, False])
        self.assertIs(assert_type(region.contains(0.0, 0.0), bool), True)
        inside = assert_type(region.contains(self.x, self.y, self.z), npt.NDArray[np.bool_])
        self.assertEqual(inside.tolist(), [True, False])
        self.assertIs(assert_type(region.contains(1.0, 0.0, 0.0), bool), True)


class ReturnTypeTestCase(unittest.TestCase):
    """Return types are the concrete types the bindings return."""

    def test_box3d_center(self) -> None:
        center = assert_type(Box3d(Vector3d(2.0, 0.0, 0.0), 1.0, 1.0, 1.0).getCenter(), Vector3d)
        self.assertIsInstance(center, Vector3d)
        self.assertAlmostEqual(center.normalize(), 2.0)


class NumericArgumentTestCase(unittest.TestCase):
    """numpy scalars are accepted for integer and floating-point arguments."""

    def test_integers(self) -> None:
        pixelization = HtmPixelization(np.int64(3))
        self.assertEqual(pixelization.getLevel(), 3)
        index = np.uint64(pixelization.universe()[0][0])
        self.assertIsInstance(pixelization.pixel(index), ConvexPolygon)
        self.assertEqual(HtmPixelization.level(index), 3)
        self.assertTrue(RangeSet(np.int64(1), np.int64(5)).contains(np.int32(2)))
        self.assertEqual(Chunker(np.int64(85), np.int64(12)).numStripes, 85)
        self.assertEqual(mortonIndexInverse(mortonIndex(np.uint32(1), np.uint32(2))), (1, 2))

    def test_floats(self) -> None:
        self.assertAlmostEqual(Angle.fromDegrees(np.float32(90.0)).asRadians(), math.pi / 2, places=6)
        self.assertAlmostEqual(LonLat.fromDegrees(np.float32(10.0), np.int64(5)).getLat().asDegrees(), 5.0)
        self.assertEqual(Interval1d(np.float32(1.0), np.float32(2.0)).getSize(), 1.0)
        scaled = assert_type(Vector3d(1.0, 0.0, 0.0) * np.float32(2.0), Vector3d)
        self.assertEqual(scaled.x(), 2.0)

    def test_indices(self) -> None:
        i = np.int64(1)
        matrix = Matrix3d(1, 2, 3, 4, 5, 6, 7, 8, 9)
        self.assertEqual(assert_type(matrix[i], Vector3d), Vector3d(4, 5, 6))
        self.assertEqual(matrix[i, np.int32(2)], 6.0)
        self.assertEqual(assert_type(matrix.getRow(i), Vector3d), Vector3d(4, 5, 6))
        self.assertEqual(assert_type(matrix.getColumn(i), Vector3d), Vector3d(2, 5, 8))
        self.assertEqual(assert_type(Vector3d(1, 2, 3)[i], float), 2.0)
        self.assertEqual(assert_type(UnitVector3d.Y()[i], float), 1.0)
        self.assertEqual(assert_type(Box3d(Vector3d(1, 2, 3))[i], Interval1d), Interval1d(2.0))
        self.assertEqual(assert_type(RangeSet([(1, 3), (5, 7)])[i], tuple[int, int]), (5, 7))


if __name__ == "__main__":
    unittest.main()
