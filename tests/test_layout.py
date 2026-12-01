import pytest

from printstudio.layout import (
    booklet,
    booklet_sides,
    grid,
    pack,
    photo,
    poster,
    sequence,
)
from printstudio.model import Asset, Element, Page, convert
from printstudio.render import rotated_box


def assets(count, width=80, height=100):
    return [
        Asset("unused.pdf", "pdf", width, height, page=index, label=str(index + 1))
        for index in range(count)
    ]


def test_units_round_trip_with_print_dpi():
    assert convert(25.4, "mm", "px", 600) == pytest.approx(600)
    assert convert(1, "in", "pt") == pytest.approx(72)
    assert convert(3.5, "cm", "mm") == pytest.approx(35)
    assert convert(convert(297, "mm", "px", 1200), "px", "mm", 1200) == pytest.approx(
        297
    )


def test_sequence_retains_blanks_duplicates_and_explicit_reverse():
    assert sequence("1-3, 5x2,blank,4-2", 5) == [0, 1, 2, 4, 4, None, 3, 2, 1]
    assert sequence("odd", 6) == [0, 2, 4]
    assert sequence("even", 6) == [1, 3, 5]
    with pytest.raises(ValueError):
        sequence("1-8", 5)


@pytest.mark.parametrize(
    ("order", "ordered"),
    [
        ("row", [(10, 10), (53, 10), (10, 54), (53, 54)]),
        ("column", [(10, 10), (10, 54), (53, 10), (53, 54)]),
        ("rtl", [(53, 10), (10, 10), (53, 54), (10, 54)]),
        ("snake", [(10, 10), (53, 10), (53, 54), (10, 54)]),
        ("reverse", [(53, 54), (10, 54), (53, 10), (10, 10)]),
    ],
)
def test_grid_places_cells_in_requested_order(order, ordered):
    sources = assets(5)
    pages = grid(sources, Page(92, 100), rows=2, cols=2, gap_x=14, gap_y=8, order=order)
    assert [(element.x, element.y) for element in pages[0].elements] == ordered
    assert [(item.asset, item.x, item.y) for item in pages[1].elements] == [
        (sources[4].id, *ordered[0])
    ]


def test_grid_blank_does_not_shift_following_cell():
    first, third = assets(2)
    page = grid([first, None, third], Page(100, 100), rows=2, cols=2, gap_x=0, gap_y=0)[
        0
    ]
    assert [(item.asset, item.x, item.y) for item in page.elements] == [
        (first.id, 10, 10),
        (third.id, 10, 50),
    ]


def test_known_saddle_stitch_sheets_and_tail_padding():
    assert list(booklet_sides(8)) == [(0, 0, (7, 0), (1, 6)), (0, 1, (5, 2), (3, 4))]
    assert list(booklet_sides(10, 8)) == [
        (0, 0, (7, 0), (1, 6)),
        (0, 1, (5, 2), (3, 4)),
        (1, 0, (None, 8), (9, None)),
    ]
    assert list(booklet_sides(5, binding="right")) == [
        (0, 0, (0, None), (None, 1)),
        (0, 1, (2, None), (4, 3)),
    ]


@pytest.mark.parametrize("length", [1, 2, 3, 4, 5, 8, 15, 16, 17, 25, 33, 96])
@pytest.mark.parametrize("signature", [0, 4, 8, 12, 16, 24, 32])
@pytest.mark.parametrize("binding", ["left", "right", "top"])
def test_folding_and_nesting_each_signature_reconstructs_read_order(
    length, signature, binding
):
    printed = list(booklet_sides(length, signature, binding))
    read = []
    for section in range(1 + printed[-1][0]):
        sheets = [sheet for sheet in printed if sheet[0] == section]
        inner = []
        outer = []
        for _, _, front, back in sheets:
            if binding == "right":
                inner.extend((front[0], back[1]))
                outer[0:0] = [back[0], front[1]]
            else:
                inner.extend((front[1], back[0]))
                outer[0:0] = [back[1], front[0]]
        assert [value is None for value in inner + outer] == sorted(
            value is None for value in inner + outer
        )
        read.extend(value for value in inner + outer if value is not None)
    assert read == list(range(length))


@pytest.mark.parametrize(
    ("binding", "width", "height", "matching_axis"),
    [
        ("left", 297, 210, "short"),
        ("right", 297, 210, "short"),
        ("left", 210, 297, "long"),
        ("top", 210, 297, "short"),
        ("top", 297, 210, "long"),
    ],
)
def test_duplex_axis_keeps_front_and_turns_the_back_when_needed(
    binding, width, height, matching_axis
):
    source = assets(4)
    sheet = Page(width, height, (7, 9, 12, 14))
    normal = booklet(source, sheet, binding=binding, flip=matching_axis)
    other = booklet(
        source,
        sheet,
        binding=binding,
        flip="long" if matching_axis == "short" else "short",
    )
    assert [(item.x, item.y, item.rotation) for item in normal[0].elements] == [
        (item.x, item.y, item.rotation) for item in other[0].elements
    ]
    for first, second in zip(normal[1].elements, other[1].elements):
        assert first.asset == second.asset
        assert second.rotation - first.rotation == 180
        assert second.x == pytest.approx(width - first.x - first.w)
        assert second.y == pytest.approx(height - first.y - first.h)


def test_explicit_blank_and_creep_in_booklet():
    source = assets(8)
    source[2] = None
    model = Page(297, 210)
    baseline = booklet(source, model, thickness=0)
    compensated = booklet(source, model, thickness=0.12)
    assert [item.asset for item in compensated[2].elements] == [source[5].id]
    assert compensated[2].elements[0].x == pytest.approx(
        baseline[2].elements[0].x + 0.12
    )
    assert compensated[3].elements[1].x == pytest.approx(
        baseline[3].elements[1].x - 0.12
    )


def test_poster_overlap_coordinates_and_last_tile_extent():
    page = Page(210, 297, (10, 12, 10, 10))
    tiles = poster(assets(1)[0], page, 370, 400, overlap=10)
    assert [tile.name for tile in tiles] == ["R1 · C1", "R1 · C2", "R2 · C1", "R2 · C2"]
    left, right, lower = [tile.elements[0] for tile in tiles[:3]]
    assert (left.crop[2] - right.crop[0]) * 370 == pytest.approx(10)
    assert (left.crop[3] - lower.crop[1]) * 400 == pytest.approx(10)
    assert tiles[-1].elements[0].crop[-2:] == pytest.approx((1, 1))
    reversed_tiles = poster(assets(1)[0], page, 370, 400, overlap=10, order="reverse")
    assert [tile.name for tile in reversed_tiles] == [
        tile.name for tile in reversed(tiles)
    ]
    with pytest.raises(ValueError):
        poster(assets(1)[0], page, 370, 400, overlap=10, columns=1)


def test_id_photo_reuses_first_sheet_without_a_second_sheet_offset():
    sheets = photo(
        assets(1),
        Page(100, 100, (0, 0, 0, 0)),
        width=25,
        height=35,
        gap=0,
        copies=8,
        used=1,
        rotate=False,
        border=False,
    )
    assert [item.y for item in sheets[0].elements] == [35] * 4
    assert [item.y for item in sheets[1].elements] == [0] * 4
    assert {(item.w, item.h) for sheet in sheets for item in sheet.elements} == {
        (25, 35)
    }


def test_packer_avoids_used_area_and_overlaps_with_mixed_sizes():
    reserved = (10, 10, 84, 30)
    sheet = Page(104, 110)
    elements = [
        Element("rect", 0, 0, width, height, rotation=angle)
        for width, height, angle in [
            (25, 24, 0),
            (32, 18, 90),
            (27, 12, 30),
            (16, 51, 0),
            (28, 40, 0),
            (70, 20, 0),
        ]
    ]
    packed = pack(elements, sheet, 2, True, used=[reserved])
    assert {item.id for page in packed for item in page.elements} == {
        item.id for item in elements
    }
    for number, page in enumerate(packed):
        occupied = [reserved] if number == 0 else []
        for item in page.elements:
            l, t, w, h = rotated_box(item)
            assert l >= 10 - 1e-8 and t >= 10 - 1e-8
            assert l + w <= 94 + 1e-8 and t + h <= 100 + 1e-8
            assert all(
                l + w <= x + 1e-8
                or x + width <= l + 1e-8
                or t + h <= y + 1e-8
                or y + height <= t + 1e-8
                for x, y, width, height in occupied
            )
            occupied.append((l, t, w, h))


def test_scan_tiles_are_joined_at_fixed_size_after_trimming_overlaps():
    from printstudio.layout import stitch

    master = assets(4)
    sheet = stitch(master, 2, 2, 220, 300, overlap=10)[0]
    assert (sheet.width, sheet.height) == (220, 300)
    assert [(item.asset, item.x, item.y) for item in sheet.elements] == [
        (master[0].id, 0, 0),
        (master[1].id, 110, 0),
        (master[2].id, 0, 150),
        (master[3].id, 110, 150),
    ]
    assert sheet.elements[-1].crop == pytest.approx((10 / 120, 10 / 160, 1, 1))
