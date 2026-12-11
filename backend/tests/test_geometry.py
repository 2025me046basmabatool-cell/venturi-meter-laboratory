"""Tests for core/geometry.py: areas, hydraulic diameters, measured dimensions, cone angles."""
import math

import pytest

from core.config_loader import load_geometry_config
from core.geometry import (SHAPES, cone_included_angles_deg, cross_section_area, geometry_from_config,
                           hydraulic_diameter, inlet_area, passage_at, throat_area, total_length, wetted_perimeter)

CONFIG = load_geometry_config()


def test_circular_area_perimeter():
    assert cross_section_area("circular", {"diameter": 0.025}) == pytest.approx(math.pi * 0.025 ** 2 / 4)
    assert wetted_perimeter("circular", {"diameter": 0.025}) == pytest.approx(math.pi * 0.025)


def test_rectangular_and_square_area_perimeter():
    assert cross_section_area("rectangular", {"width": 0.04, "height": 0.02}) == pytest.approx(0.0008)
    assert wetted_perimeter("rectangular", {"width": 0.04, "height": 0.02}) == pytest.approx(0.12)
    assert cross_section_area("square", {"side": 0.03}) == pytest.approx(0.0009)
    assert wetted_perimeter("square", {"side": 0.03}) == pytest.approx(0.12)


def test_hydraulic_diameter():
    assert hydraulic_diameter("circular", {"diameter": 0.025}) == pytest.approx(0.025)
    assert hydraulic_diameter("square", {"side": 0.03}) == pytest.approx(0.03)
    assert hydraulic_diameter("rectangular", {"width": 0.04, "height": 0.02}) == pytest.approx(0.0266667, rel=1e-4)


def test_all_three_inlet_areas_are_equal():
    areas = [inlet_area(geometry_from_config(CONFIG, shape)) for shape in SHAPES]
    assert max(areas) / min(areas) == pytest.approx(1.0, abs=0.001)      # within 0.1 %
    assert areas[0] == pytest.approx(490.87e-6, rel=1e-3)


def test_cone_angles_are_14_and_21_degrees_for_all_shapes():
    for shape in SHAPES:
        converging, diverging = cone_included_angles_deg(geometry_from_config(CONFIG, shape))
        assert converging == pytest.approx(14.0, abs=0.05)
        assert diverging == pytest.approx(21.0, abs=0.05)


def test_total_length_and_circular_throat():
    geometry = geometry_from_config(CONFIG, "circular")
    assert total_length(geometry) == pytest.approx(0.15154)
    assert throat_area(geometry) == pytest.approx(math.pi * 0.010 ** 2 / 4)


def test_area_smallest_at_throat():
    for shape in SHAPES:
        geometry = geometry_from_config(CONFIG, shape)
        assert passage_at(geometry, 0.08608)[0] == pytest.approx(throat_area(geometry))
        assert passage_at(geometry, 0.05)[0] < passage_at(geometry, 0.0)[0]
