import unittest
from unittest import mock

import numpy as np

from crdesigner.verification_repairing.verification.hol.functions.predicates import (
    lanelet_predicates,
)

_signed_lateral_offsets = lanelet_predicates._signed_lateral_offsets
_wrong_left_right_boundary_side = lanelet_predicates._wrong_left_right_boundary_side


class TestSignedLateralOffsets(unittest.TestCase):
    def test_straight_polyline(self):
        polyline = np.array([[0.0, 0.0], [10.0, 0.0]])
        points = np.array([[2.0, 1.5], [5.0, -2.0], [7.0, 0.0]])

        offsets = _signed_lateral_offsets(polyline, points)

        np.testing.assert_allclose(offsets, [1.5, -2.0, 0.0])

    def test_reversed_polyline_flips_sign(self):
        polyline = np.array([[10.0, 0.0], [0.0, 0.0]])
        points = np.array([[2.0, 1.5], [5.0, -2.0]])

        offsets = _signed_lateral_offsets(polyline, points)

        np.testing.assert_allclose(offsets, [-1.5, 2.0])

    def test_curved_polyline_uses_closest_segment(self):
        # L-shaped polyline: east along x-axis, then north along x = 10
        polyline = np.array([[0.0, 0.0], [10.0, 0.0], [10.0, 10.0]])
        points = np.array([[9.0, 5.0], [11.0, 5.0]])

        offsets = _signed_lateral_offsets(polyline, points)

        np.testing.assert_allclose(offsets, [1.0, -1.0])

    def test_unordered_points(self):
        polyline = np.array([[0.0, 0.0], [5.0, 0.0], [10.0, 0.0]])
        points = np.array([[8.0, 1.0], [1.0, 1.0], [5.0, 1.0], [3.0, 1.0]])

        offsets = _signed_lateral_offsets(polyline, points)

        np.testing.assert_allclose(offsets, [1.0, 1.0, 1.0, 1.0])


class TestWrongLeftRightBoundarySide(unittest.TestCase):
    def setUp(self):
        xs = np.linspace(0.0, 20.0, 11)
        self.left = np.stack([xs, np.full_like(xs, 1.75)], axis=1)
        self.right = np.stack([xs, np.full_like(xs, -1.75)], axis=1)
        self.center = (self.left + self.right) / 2

    def test_correct_assignment(self):
        self.assertFalse(_wrong_left_right_boundary_side(self.center, self.left, self.right))

    def test_swapped_assignment(self):
        self.assertTrue(_wrong_left_right_boundary_side(self.center, self.right, self.left))

    def test_fallback_when_curvilinear_projection_fails(self):
        """Regression test for issue #47: no TypeError if the CCS fails for all parameters."""
        with mock.patch.object(
            lanelet_predicates,
            "CurvilinearCoordinateSystem",
            side_effect=RuntimeError("projection failed"),
        ):
            with self.assertLogs(level="WARNING"):
                self.assertFalse(
                    _wrong_left_right_boundary_side(self.center, self.left, self.right)
                )
            with self.assertLogs(level="WARNING"):
                self.assertTrue(_wrong_left_right_boundary_side(self.center, self.right, self.left))

    def test_fallback_with_unordered_boundary_nodes(self):
        rng = np.random.default_rng(47)
        order = rng.permutation(len(self.left))
        left_unordered = self.left[order]
        right_unordered = self.right[order]
        with mock.patch.object(
            lanelet_predicates,
            "CurvilinearCoordinateSystem",
            side_effect=RuntimeError("projection failed"),
        ):
            with self.assertLogs(level="WARNING"):
                self.assertFalse(
                    _wrong_left_right_boundary_side(self.center, left_unordered, right_unordered)
                )
