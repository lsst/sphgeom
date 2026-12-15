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

import sys
import unittest

from lsst.sphgeom import (
    Angle,
    AngleInterval,
    Box,
    Circle,
    Ellipse,
    LonLat,
    NormalizedAngle,
    NormalizedAngleInterval,
    UnitVector3d,
)

if sys.version_info >= (3, 11):
    from typing import assert_type
else:

    def assert_type(val, typ, /):
        """Return the value unchanged, as `typing.assert_type` does."""
        return val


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
