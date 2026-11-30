#!/usr/bin/env python3
"""Exclude individual normalized D(18) third matchings by shared signed views."""

import argparse
from collections import Counter
from concurrent.futures import ProcessPoolExecutor, as_completed
from functools import cache, lru_cache, partial
import gzip
from hashlib import sha256
from io import StringIO
from itertools import combinations, groupby, islice
import json
from multiprocessing import get_all_start_methods, get_context
from pathlib import Path
import subprocess
from tempfile import NamedTemporaryFile, TemporaryDirectory
from time import monotonic

from augmentation_cover import (
    compile_size_five_screen, idle_signed_slice, maximal_thirds, maximum_idle_size, screen_idle_slices,
    screen_maximal_thirds, size_five_counts, third_representatives,
)
from dense_third_census import six_frontier
from joint_third_augmentation import fourth_augmentation_rules, joint_third_augmentation
from nine_wire_merge_atlas import merge_catalogue
from r0381_block_merger import (
    SINGLETON_MATCHING, SINGLETON_PREFIX, compile_fiber_counter, compile_token, rank_sixth_excludes, replay_catalogues,
)
from r0381_sparse_thirds import (
    CERTIFICATE, COVER, HAND, HERE, WIDTH, cut_three_symmetry_orders, edge_bits, fastcore, image_lookup,
    mate_constraints, read_enumerated_matchings, signed_prefix_view, signed_views, trace_cut, trace_third,
    write_atlas, write_views,
)
from r0381_third_cover import augmentable_pairs, diamond_prefix, single_sentinel_scopes
from signed_fourth_cover import fourth_scopes, image_slices, matching_slices, projection_input, screen_fourths
from ten_real_merger import check_cycle, ten_real_obstruction
from d17_fourth_compatibility import lift
from two_layer_path_shift import (
    earlier_cover_replacement, earlier_fourth_replacements, fourth_conditioned_third_replacements,
    fourth_idle_rewrite_rules, fourth_order_replacements, fourth_path_conflicts, relabel_word,
    retained_fourth_additions, six_wire_path_replacements, six_wire_third_replacement, third_replacement,
)


BRANCHES = {
    'n18-r0047': (((0, 1), (2, 4), (5, 9), (11, 14), (15, 16)), (642_630, 212)),
    'n18-r0116': (((0, 8), (1, 14), (2, 13), (4, 7), (6, 16), (10, 12)), (1_379_815, 61)),
}
PATH_SHIFT_COUNTS = {'n18-r0047': (322_504, 140), 'n18-r0116': (989_810, 45)}
SIZE_FIVE_CASE = 'n18-r0047'
SIZE_FIVE_PROJECTED = {
    'n18-r0009': ((17_152, 1_536, 5, 5), 7_449_588),
    'n18-r0173': ((1_932, 832, 26, 4), 7_655_950),
}
RICH_SIZE_FIVE_COUNTS = {
    'n18-r0000': ((64_752, 21_600, 44, 44),
                  (2_738_937, 1_119_274, 901_523, 878_693, 1_711_446, 693_338, 911_611, 118_290,
                   884_353, 966_666, 1_407_505, 947_483, 153_846, 678_493, 186_204, 830_602,
                   272_620, 229_049, 391_696, 458_312, 626_009, 884_995, 968_086, 219_283, 752_083,
                   157_414, 890_067, 580_242, 600_229, 1_052_723, 258_981, 322_342, 515_315, 267_316,
                   211_140), (812, 161)),
    'n18-r0006': ((5_536, 1_040, 71, 71),
                  (101_983, 161_441, 73_775, 77_117, 77_061, 180_867, 171_331, 118_538, 114_507,
                   61_184, 54_665, 68_728, 25_398, 61_491, 57_530, 58_330), (0, 0)),
    'n18-r0010': ((17_280, 1_560, 37, 37),
                  (1_064_666, 1_991_164, 658_992, 909_403, 1_160_218, 2_204_776, 1_795_439, 2_211_915,
                   549_423, 200_012, 502_737, 647_147, 573_667, 534_840, 538_080, 140_886, 236_626,
                   742_345, 591_424, 854_770, 361_869, 502_048, 616_576, 509_922, 749_293, 582_519,
                   849_513, 698_199), (2, 0)),
    'n18-r0011': ((2_082, 1_104, 18, 4), (29_754,), (0, 0)),
    'n18-r0254': ((47, 17, 17, 17), (), (0, 0)),
    'n18-r0007': ((9_504, 4_896, 18, 18),
                  (147_376, 86_699, 112_380, 232_872, 49_852, 96_187, 147_702, 65_122, 148_945,
                   152_486, 50_451, 79_901, 166_499, 74_743, 60_364, 118_878, 25_952), (0, 0)),
    'n18-r0012': ((2_760, 720, 45, 45), (111_565, 206_067, 144_584, 210_512, 102_872, 133_775), (0, 0)),
    'n18-r0013': ((23_256, 3_392, 63, 56),
                  (87_343, 57_776, 47_658, 107_569, 87_008, 84_346, 105_855, 111_030, 104_186,
                   181_518, 177_826, 110_947, 186_826, 259_073, 137_904, 123_050, 99_222, 113_677), (0, 0)),
    'n18-r0025': ((5_064, 2_208, 52, 52),
                  (131_628, 160_525, 3_618, 182_795, 107_265, 10_208, 15_367, 202_468, 177_663,
                   191_453, 11_646, 22_268, 139_623, 135_380, 80_028, 49_216, 16_405, 73_628,
                   107_079, 73_426, 135_002, 84_310, 110_885, 160_173, 5_917, 59_730, 38_316,
                   88_444, 52_036, 141_931, 80_800, 75_382, 90_506, 81_180, 72_993, 73_273,
                   39_845, 4_166, 88_706, 72_823, 157_317, 82_381, 48_797, 94_055, 20_629,
                   68_894, 31_828, 94_780, 53_083, 64_896, 70_009), (0, 0)),
    'n18-r0031': ((9_120, 1_008, 35, 35),
                  (935_902, 807_686, 219_527, 324_258, 265_898, 408_883, 671_838, 604_628,
                   110_166, 97_028, 568_236, 633_907, 939_682, 640_541, 763_908, 416_753,
                   586_561, 614_754, 501_335, 468_338, 383_967, 388_461, 244_898, 553_775,
                   452_277, 653_430, 561_021, 424_293, 438_462, 301_727, 365_353, 318_817), (0, 0)),
    'n18-r0037': ((3_000, 488, 64, 64),
                  (755_604, 1_331_985, 489_222, 586_395, 667_745, 730_378, 570_976, 882_829,
                   489_769, 590_439, 812_902, 657_423, 824_419, 549_554, 634_076, 561_783,
                   611_556, 625_041, 1_122_190, 1_090_128, 1_256_267, 702_007, 905_520, 532_200,
                   631_763, 432_531, 267_634, 308_690, 387_658, 430_731, 745_914, 513_746, 785_520,
                   407_364, 568_675, 439_964, 562_161, 580_111, 477_511, 466_668, 531_014, 760_321,
                   445_382, 454_981, 530_640, 416_631, 459_680, 517_630, 638_731, 599_050), (0, 0)),
    'n18-r0038': ((1_672, 292, 38, 38),
                  (44_051, 19_632, 45_899, 15_118, 36_987, 24_368, 18_686, 25_990, 39_940, 23_939,
                   27_225, 47_636, 23_309, 46_552, 21_924), (0, 0)),
    'n18-r0039': ((3_976, 180, 25, 25),
                  (563_805, 179_248, 774_604, 118_188, 226_648, 198_399, 202_874, 176_486, 554_540,
                   269_024, 371_398, 74_653, 370_228, 275_015, 45_544, 444_834, 319_182), (5, 5)),
    'n18-r0048': ((1_464, 1_320, 24, 22), (1_582, 308, 656, 344, 518, 148, 794, 308), (0, 0)),
    'n18-r0073': ((6_184, 2_884, 150, 93),
                  (60_770, 143_253, 64_061, 40_459, 37_693, 53_334, 137_321, 149_486,
                   100_282, 128_803, 55_033, 40_210, 57_370, 165_533, 150_414, 164_072,
                   193_154, 131_839, 113_548, 133_674, 103_951, 151_576, 128_083, 182_785,
                   65_148, 123_870, 160_527, 126_663, 128_103, 165_576, 127_289, 129_247, 102_373), (0, 0)),
    'n18-r0110': ((3_368, 352, 44, 44),
                  (21_918, 60_186, 25_689, 90_789, 52_063, 61_074, 34_275, 116_072, 29_467, 18_514,
                   20_781, 72_496, 124_309, 12_735, 13_277, 14_931, 23_261, 44_138, 29_097, 31_880,
                   36_159, 49_507), (0, 0)),
    'n18-r0148': ((730, 154, 77, 77),
                  (21_260, 14_532, 28_203, 22_455, 18_791, 41_220, 46_696, 37_578, 198_963,
                   183_748, 182_747, 14_541, 17_638, 9_913, 9_800, 64_521, 26_407, 22_538,
                   23_706, 45_477, 162_811, 20_981, 25_880, 33_808, 54_296, 168_461, 13_538,
                   61_349, 30_647, 45_023, 160_930), (0, 0)),
    'n18-r0153': ((1_554, 122, 61, 61),
                  (10_224, 37_969, 9_315, 38_749, 51_366, 9_832, 9_504, 14_436, 43_055,
                   14_811, 61_317, 57_547, 13_907, 12_492, 10_432, 31_864, 2_944, 11_527,
                   46_765, 2_448, 40_916, 10_548, 10_030, 3_733, 3_844, 7_420, 44_077, 7_342, 37_120),
                  (0, 0)),
    'n18-r0155': ((3_000, 732, 61, 61),
                  (71_760, 17_705, 60_021, 52_541, 35_192, 87_606, 32_340, 51_520, 72_102, 40_752,
                   49_045, 36_582, 57_867, 31_044, 20_444, 57_432, 30_232, 42_035, 74_247, 26_589,
                   74_627, 22_677, 73_083, 113_768, 78_246, 37_630, 61_260, 80_116, 34_219, 59_147,
                   77_367, 83_104, 5_514, 51_943, 29_466, 81_641, 23_012, 30_098, 23_276, 13_877,
                   37_435, 23_110, 38_817, 19_334, 68_766, 11_193, 39_780, 60_127, 3_543, 34_284,
                   17_552, 30_874, 38_779, 20_948, 54_227, 31_372, 5_998, 21_650, 7_156, 25_545,
                   13_032), (0, 0)),
    'n18-r0156': ((1_680, 576, 26, 26),
                  (33_625, 17_913, 67_485, 56_509, 34_927, 49_613, 45_914, 28_770, 61_613,
                   67_968, 48_983, 59_705, 38_593, 24_562, 49_843, 31_914, 20_716, 39_839, 27_022), (0, 0)),
    'n18-r0198': ((407, 96, 24, 24),
                  (8_879, 23_505, 6_076, 10_829, 15_832, 6_836, 7_771, 15_291, 18_150,
                   10_551, 11_954, 9_729, 11_875, 8_368, 7_334, 18_544, 16_643, 5_495,
                   5_566, 10_862, 11_027, 3_234, 11_847, 11_313), (0, 0)),
    'n18-r0311': ((645, 423, 63, 63),
                  (5_007, 4_121, 4_998, 7_299, 6_661, 2_781, 58_978, 2_688, 3_765,
                   40_077, 29_162, 27_948, 31_026, 23_136, 2_032, 10_197, 1_906, 7_906,
                   567, 6_931, 7_461, 6_857, 543, 6_649, 1_979, 12_867, 5_558,
                   4_932, 4_498, 5_078, 9_425, 1_612, 4_769, 9_447, 4_555, 663,
                   603, 1_314, 7_781, 4_977, 5_155, 5_877, 2_630, 2_656), (0, 0)),
    'n18-r0329': ((570, 108, 11, 11), (772, 238, 2_381, 4_760, 582, 136, 238, 147, 44, 1_413, 7_507),
                  (0, 0)),
}
RICH_SIZE_FIVE_SIX_WIRE = {'n18-r0000', 'n18-r0025', 'n18-r0031', 'n18-r0037', 'n18-r0048', 'n18-r0073',
                          'n18-r0110', 'n18-r0148', 'n18-r0153', 'n18-r0155', 'n18-r0156', 'n18-r0198',
                          'n18-r0311'}
R0039_SIXTH_PRODUCTS = (
    ((2, 3, 5, 6, 9, 11, 12, 15, 16), (7, 14, 17), ((2, 3), (9, 11))),
    ((2, 5, 6, 9, 10, 11, 12, 15, 16), (3, 7, 14, 17), ((9, 11),)),
)
RICH_SEVEN_EXAMPLES = {
    'n18-r0116': (
        (((0, 8), (3, 14), (4, 12), (5, 7), (6, 15), (9, 17), (11, 13)), 1_230_415, 0),
        (((0, 8), (1, 14), (2, 7), (4, 12), (5, 10), (6, 16), (11, 15)), 1_387_882, 0),
        (((0, 9), (2, 17), (3, 14), (4, 16), (6, 7), (8, 11), (12, 13)), 6_975_721, 4),
    ),
    'n18-r0169': (
        (((1, 7), (2, 11), (3, 10), (5, 16), (6, 9), (13, 17), (14, 15)), 53_334, 0),
        (((1, 11), (2, 7), (3, 6), (5, 10), (8, 17), (9, 16), (14, 15)), 139_837, 0),
        (((1, 9), (2, 7), (3, 6), (5, 8), (10, 17), (11, 16), (14, 15)), 67_234, 6),
    ),
}
RICH_SEVEN_SIXTH_REFS = {'n18-r0169': (8, 78)}
FIXED_THIRD_LEMMAS = {
    'n18-r0169-shared-transfer': (
        'n18-r0169', ((0, 4), (1, 5), (2, 8), (6, 9), (10, 12), (11, 13), (14, 15), (16, 17)),
        (1_879_156, 383, 356, (8_195, 8_184, 11, 0)),
    ),
    'n18-r0169-third-4045': (
        'n18-r0169', ((0, 1), (2, 4), (3, 5), (6, 8), (7, 9), (10, 12), (11, 16), (13, 17)),
        (5_081_284, 1_465, 1_087, (25_472, 25_309, 163, 0)),
    ),
    'n18-r0381-third-23880': (
        'n18-r0381', ((0, 1), (2, 4), (3, 16), (5, 17), (6, 10), (7, 14), (8, 12), (9, 13)),
        (2_755_922, 5, 5, (161, 161, 0, 0)),
    ),
    'n18-r0381-third-24063': (
        'n18-r0381', ((0, 1), (2, 4), (3, 16), (6, 8), (7, 9), (10, 14), (11, 15), (12, 17)),
        (2_058_960, 76, 45, (3_401, 3_401, 0, 0)),
    ),
    'n18-r0381-third-35105': (
        'n18-r0381', ((0, 1), (2, 6), (3, 7), (4, 10), (5, 17), (8, 12), (9, 13), (14, 16)),
        (2_731_771, 136, 71, (5_815, 5_793, 22, 0)),
    ),
    'n18-r0381-third-58149': (
        'n18-r0381', ((0, 4), (1, 5), (2, 8), (3, 14), (6, 15), (9, 12), (10, 16), (13, 17)),
        (951_444, 0, 0, (0, 0, 0, 0)),
    ),
    'n18-r0381-third-63963': (
        'n18-r0381', ((0, 4), (1, 6), (2, 8), (3, 9), (7, 14), (10, 15), (11, 16), (12, 17)),
        (1_182_727, 0, 0, (0, 0, 0, 0)),
    ),
    'n18-r0381-third-40077': (
        'n18-r0381', ((0, 1), (2, 6), (3, 16), (4, 8), (5, 17), (7, 12), (10, 14), (11, 15)),
        (2_043_497, 1, 0, (0, 0, 0, 0)),
    ),
    'n18-r0381-third-34527': (
        'n18-r0381', ((0, 1), (2, 6), (3, 7), (4, 8), (5, 17), (9, 12), (10, 13), (14, 16)),
        (2_943_243, 0, 0, (0, 0, 0, 0)),
    ),
    'n18-r0381-third-40423': (
        'n18-r0381', ((0, 1), (2, 6), (3, 16), (4, 10), (5, 11), (7, 14), (8, 15), (12, 17)),
        (2_506_645, 3, 3, (11, 11, 0, 0)),
    ),
    'n18-r0381-third-7058': (
        'n18-r0381', ((0, 1), (2, 4), (3, 6), (5, 8), (7, 16), (10, 14), (11, 15), (12, 17)),
        (2_850_005, 0, 0, (0, 0, 0, 0)),
    ),
    'n18-r0381-third-35340': (
        'n18-r0381', ((0, 1), (2, 6), (3, 7), (4, 10), (8, 17), (11, 14), (12, 13), (15, 16)),
        (5_664_438, 60, 35, (267, 0, 0, 267)),
    ),
    'n18-r0381-third-23566': (
        'n18-r0381', ((0, 1), (2, 4), (3, 16), (5, 10), (6, 14), (7, 15), (8, 17), (11, 12)),
        (2_067_951, 1, 1, (3, 0, 0, 3)),
    ),
    'n18-r0381-third-19501': (
        'n18-r0381', ((0, 1), (2, 4), (3, 10), (5, 17), (6, 7), (8, 12), (9, 13), (14, 16)),
        (5_288_419, 6, 6, (11, 0, 0, 11)),
    ),
    'n18-r0381-third-59270': (
        'n18-r0381', ((0, 4), (1, 5), (2, 8), (6, 14), (7, 15), (9, 12), (10, 16), (13, 17)),
        (381_577, 6, 0, (0, 0, 0, 0)),
    ),
    'n18-r0381-third-21759': (
        'n18-r0381', ((0, 1), (2, 4), (3, 10), (6, 14), (7, 15), (8, 9), (11, 16), (12, 17)),
        (5_712_225, 52, 28, (24, 0, 0, 24)),
    ),
    'n18-r0381-third-5344': (
        'n18-r0381', ((0, 1), (2, 4), (3, 5), (6, 10), (7, 16), (8, 14), (11, 15), (12, 17)),
        (3_117_363, 0, 0, (0, 0, 0, 0)),
    ),
}
EARLY_FIXED_LEMMAS = {
    'n18-r0381-third-19501', 'n18-r0381-third-21759', 'n18-r0381-third-23566', 'n18-r0381-third-34527',
    'n18-r0381-third-35340', 'n18-r0381-third-40077', 'n18-r0381-third-40423', 'n18-r0381-third-58149',
    'n18-r0381-third-5344', 'n18-r0381-third-59270', 'n18-r0381-third-63963', 'n18-r0381-third-7058',
}
R0381_DENSE_SIXTH_REFS = (1, 8, 78, 87, 130)
R0002_LAST_THIRD = ((0, 4), (1, 9), (5, 16), (8, 12), (13, 17))
R0002_LAST_SIXTH_REFS = (91, 111)
R0002_SIX_THIRD = ((0, 8), (1, 13), (3, 15), (4, 12), (5, 11), (7, 9))
R0002_DENSE_SIX_THIRD = ((0, 13), (1, 17), (3, 15), (4, 8), (5, 11), (7, 9))
R0002_DENSE_SIXTH_REFS = (10, 13, 78, 89, 90, 130)
R0379_SIX_SAMPLES = {
    0: (8_162, 5_649, 5_258), 4: (34_033, 26_323, 25_099), 101: (14_452, 7_510, 6_789),
    166: (8_495, 5_644, 5_601), 171: (11_554, 10_023, 9_078), 234: (9_646, 7_283, 6_397),
    252: (32_027, 15_159, 14_583), 321: (51_760, 42_503, 42_208),
}
VIEW_COUNTS = (8, 32, 128, 594)
BATCH_SIZE = 256
FIFTH_BATCH_SIZE = 64
CUT_FOUR_FIBER_LIMIT = 2_048
WIDE_EDGES = tuple(edge_bits(WIDTH))
SIZE_FIVE_SIXTH_REFS = (46, 82, 89)


def shifted_edges(image, earlier):
    used = {v for edge in earlier for v in edge}
    return [edge for edge in fastcore.nonredundant(WIDTH, image) if used.intersection(edge)]


def bounded_join_flags(screen, requests, size):
    result = subprocess.run([str(screen), '--bounded-choice'], input=requests.getvalue(),
                            text=True, capture_output=True, check=True)
    rows = [tuple(map(int, row.split())) for row in result.stdout.splitlines()]
    if len(rows) != size or any(i != j or flag not in (0, 1) for i, (j, flag) in enumerate(rows)):
        raise ValueError('Invalid fifth-layer replay results')
    return [bool(flag) for _, flag in rows]


def write_bounded_views(requests, index, views, atlas, active):
    write_views(requests, index, views, atlas)
    print(len(active), *(v for edge in active for v in edge), file=requests)


def atlas_key(atlas):
    return tuple((scope, tuple(rows)) for scope, rows in atlas)


@lru_cache(maxsize=4)
def atlas_header(key):
    stream = StringIO()
    write_atlas(stream, key)
    return stream.getvalue()


@lru_cache(maxsize=4)
def atlas_mates(key, *, pairwise=False):
    return mate_constraints(key, pairwise=pairwise)


def view_priority(atlas, view):
    return len(atlas[view[0]][1]), view


def projected_survivors(screen, atlas, locate, states, fourths):
    """Test signed cut-three fibers after transporting them through each fourth."""
    header = atlas_header(atlas_key(atlas))
    totals = [0] * len(VIEW_COUNTS)
    opened = []
    for offset in range(0, len(fourths), BATCH_SIZE):
        problems = []
        no_views = []
        for fourth in fourths[offset:offset + BATCH_SIZE]:
            views = sorted(set(signed_views(fourth, states, locate)), key=partial(view_priority, atlas))
            if not views:
                no_views.append(fourth)
                continue
            used = {v for edge in fourth for v in edge}
            active = [edge for edge in WIDE_EDGES if used.intersection(edge)]
            problems.append((fourth, views, active))
        for step, size in enumerate(VIEW_COUNTS):
            if problems:
                requests = StringIO()
                requests.write(header)
                for index, (_, views, active) in enumerate(problems):
                    write_bounded_views(requests, index, views[:size], atlas, active)
                flags = bounded_join_flags(screen, requests, len(problems))
                problems = [problem for problem, flag in zip(problems, flags, strict=True) if flag]
            totals[step] += len(problems) + len(no_views)
        opened.extend(no_views)
        opened.extend(fourth for fourth, _, _ in problems)
    return tuple(totals), opened


def sorted_pair_views(fibers, refs):
    for real, _, pairs in fibers:
        if len(pairs) < 3:
            yield None
            return
        paired = tuple(v for pair in pairs for v in pair)
        remaining = tuple(v for v in range(WIDTH) if real >> v & 1 and v not in paired)
        yield refs[len(pairs)], paired + remaining


def finish_fourths(counter, screen, atlas, refs, locate, image, states, fourths, *,
                   saved_fibers=None, nine_inclusions=None, nine_preimages=None, saved_nine_views=None):
    key = atlas_key(atlas)
    check_mates = atlas_mates(key)
    rejected = Counter()
    header = atlas_header(key)
    without_views, with_views = [], []
    fourths = iter(fourths)
    while batch := list(islice(fourths, BATCH_SIZE)):
        direct, pending, joined = [], [], []
        requests = StringIO()
        requests.write(header)
        for fourth in batch:
            output = fastcore.apply_layer(WIDTH, image, fourth)
            fibers = matching_slices(counter, output, 4, oriented=True)
            save = saved_fibers is not None and len(saved_fibers) < CUT_FOUR_FIBER_LIMIT
            if save:
                fibers = tuple(fibers)
            extra = list(sorted_pair_views(fibers, refs))
            if None in extra:
                rejected['first'] += 1
                continue
            transported = set()
            if nine_preimages is not None:
                mask = sum(edge_bits(WIDTH)[edge] for edge in fourth)
                transported = {(ref, order[:9]) for ref, order in nine_preimages.routed_views(fourth, mask)}
            views = check_mates([*extra, *signed_views(fourth, states, locate), *transported])
            if views is None:
                rejected['mate'] += 1
                continue
            if nine_inclusions is not None and (lifted := nine_inclusions.views(output, views)):
                views = check_mates([*views, *lifted])
                if views is None:
                    rejected['signed-inclusion'] += 1
                    continue
                transported.update(lifted)
            if transported and saved_nine_views is not None:
                saved_nine_views[fourth] = transported
            if save:
                saved_fibers[fourth] = fibers
            if not views:
                direct.append((fourth, output))
                continue
            views = sorted(views, key=partial(view_priority, atlas))[:VIEW_COUNTS[-1]]
            write_bounded_views(requests, len(pending), views, atlas, shifted_edges(output, fourth))
            pending.append((fourth, output))

        if pending:
            flags = bounded_join_flags(screen, requests, len(pending))
            joined = [row for row, flag in zip(pending, flags, strict=True) if flag]
            rejected['choice'] += len(pending) - len(joined)
        for candidates, survivors in ((direct, without_views), (joined, with_views)):
            for fourth, output in candidates:
                ten_views = matching_slices(counter, output, 4, oriented=True, width=10)
                if ten_real_obstruction(ten_views, previous=fourth) is None:
                    survivors.append(fourth)
                else:
                    rejected['ten-real'] += 1
    remaining = without_views + with_views
    for saved in (saved_fibers, saved_nine_views):
        if saved is not None:
            for fourth in saved.keys() - set(remaining):
                del saved[fourth]
    return rejected, remaining


def cut_three(prefix, third, counter, *, rich_slices=False, signed_products=None):
    prefix = tuple(tuple(map(tuple, layer)) for layer in prefix)
    third = tuple(map(tuple, third))
    if signed_products is not None:
        signed_products = tuple((tuple(real), tuple(positive), tuple(map(tuple, pairs)))
                                for real, positive, pairs in signed_products)
    return cached_cut_three(prefix, third, counter, rich_slices, signed_products)


@lru_cache(maxsize=4)
def cached_cut_three(prefix, third, counter, rich_slices, signed_products):
    image = fastcore.outputs(WIDTH, [*prefix, third])
    ordinary = trace_third(prefix, third)
    if signed_products is None:
        fibers = list(image_slices(counter, image, maximum=4 if rich_slices else 2))
    else:
        from n0116_signed_family import signed_product

        fibers = []
        for real, positive, pairs in signed_products:
            _, signs = signed_product(image, real, positive, pairs)
            matching = set(pairs)
            fibers.append((sum(1 << v for v in real), matching, trace_cut(signs, matching)))
    states = {(view[0], tuple(sorted(view[1]))): view for view in ordinary + [row[2] for row in fibers]}
    states = [states[key] for key in sorted(states, key=lambda key: (len(key[1]), key))]
    return image, ordinary, fibers, states


def restrict_fourth_constraints(legal, scopes, pairs, triples, singles, doubles):
    legal = set(legal) - singles.keys()
    bits = edge_bits(WIDTH)
    allowed = sum(bits[edge] for edge in legal)
    scopes = [(scope & allowed, minimum) for scope, minimum in scopes]
    pairs = {pair for pair in (*pairs, *doubles) if set(pair) <= legal}
    triples = [triple for triple in triples if set(triple) <= legal
               and not any(pair in pairs for pair in combinations(triple, 2))]
    return legal, scopes, sorted(pairs), triples


def transport_fourth_bans(singles, pairs, orders):
    """Transport transfer witnesses through the verified cut-three symmetries."""
    banned = set(singles)
    banned |= {tuple(sorted((order[a], order[b]))) for order in orders for a, b in banned}
    banned_pairs = set(pairs)
    banned_pairs |= {tuple(sorted(tuple(sorted((order[a], order[b]))) for a, b in pair))
                     for order in orders for pair in banned_pairs}
    return dict.fromkeys(banned), banned_pairs


def screen_third(third, *, prefix, counter, mate_screen, header, count_mates=False, catalogue_join=False,
                 path_shift=False, rich_slices=False, six_wire_paths=False, augment_fourths=False,
                 retain_fourth=False, sparse_eleven=False, fourth_rewrite_order=None, fourth_symmetries=False,
                 fixed_views=False, signed_products=None, fourth_bans=(), fourth_pair_bans=(), fixed_third=False,
                 early_cut_bank=None, checkpoint_dir=None, checkpoint_workers=1, partitioned=False,
                 snapshot=False, family_screen=None, fourth_families=()):
    if fixed_third and (path_shift or six_wire_paths or retain_fourth or fourth_rewrite_order
                        or fourth_bans or fourth_pair_bans):
        raise ValueError('A fixed-third replay requires fourth rules that preserve the third')
    if count_mates and partitioned:
        raise ValueError('The mate census requires a single fourth-matching list')
    image, ordinary, fibers, states = cut_three(prefix, third, counter, rich_slices=rich_slices,
                                                signed_products=signed_products)
    legal, scopes = fourth_scopes(prefix, third, image, ordinary, fibers, fixed_third=fixed_third)
    conflicts = set(fourth_path_conflicts(prefix, third, legal)) if path_shift else set()
    rewrites = (list(fourth_order_replacements(prefix, third, legal, order=fourth_rewrite_order))
                if fourth_rewrite_order is not None else ())
    conflicts.update(fourth for fourth, *_ in rewrites if len(fourth) == 2)
    conflicts = sorted(conflicts)
    path_triples = ()
    if six_wire_paths:
        path_triples = sorted({fourth for fourth, *_ in six_wire_path_replacements(prefix, third, legal, conflicts)})
    if retain_fourth:
        singles, doubles = retained_fourth_additions(image, third, legal, set(conflicts))
        legal, scopes, conflicts, path_triples = restrict_fourth_constraints(
            legal, scopes, conflicts, path_triples, singles, doubles)
    symmetry_orders = cut_three_symmetry_orders(image) if fourth_symmetries else ()
    if fourth_bans or fourth_pair_bans:
        banned, banned_pairs = transport_fourth_bans(fourth_bans, fourth_pair_bans, symmetry_orders)
        legal, scopes, conflicts, path_triples = restrict_fourth_constraints(
            legal, scopes, conflicts, path_triples, banned, banned_pairs)
    augmentations = fourth_augmentation_rules(image, legal, set(conflicts)) if augment_fourths else ()
    idle_rules = sorted(set(augmentations).union(fourth_idle_rewrite_rules(rewrites, legal)))
    eleven_slices = list(matching_slices(counter, image, 4, oriented=True, width=11)) if sparse_eleven else ()
    one_hit_scopes = ()
    if early_cut_bank is not None:
        one_hit_scopes = [scope for scope in early_cut_bank.fourth_scopes(counter, image, legal)
                          if not any(old & scope == old for old, _ in scopes)]
        print(f'{len(one_hit_scopes):,} additional fourth-layer scopes from the D(17) bank.', flush=True)
        if one_hit_scopes and not one_hit_scopes[0]:
            return image, states, 0, 0 if count_mates else None, []
    counted = None
    if count_mates:
        counted, survivors = screen_fourths(mate_screen, header, states, legal, scopes,
                                           conflicts=conflicts, path_triples=path_triples, augmentations=idle_rules,
                                           symmetries=symmetry_orders, fixed_views=fixed_views,
                                           one_hit_scopes=one_hit_scopes, checkpoint_dir=checkpoint_dir,
                                           checkpoint_workers=checkpoint_workers)
    count, fourths = screen_fourths(mate_screen, header, states, legal, scopes, omissions=True,
                                   catalogue_join=catalogue_join, conflicts=conflicts, path_triples=path_triples,
                                   augmentations=idle_rules, eleven_slices=eleven_slices, symmetries=symmetry_orders,
                                   fixed_views=fixed_views, one_hit_scopes=one_hit_scopes,
                                   checkpoint_dir=checkpoint_dir, checkpoint_workers=checkpoint_workers,
                                   partitioned=partitioned, snapshot=snapshot, family_screen=family_screen,
                                   fourth_families=fourth_families)
    if count_mates and (count != counted or not set(fourths).issubset(survivors)):
        raise ValueError('The two fourth-layer screens disagree')
    return image, states, count, len(survivors) if count_mates else None, fourths


def replay(case, prefix, counter, mate_screen, choice_screen, templates, atlas, merge_atlas, header,
           *, path_shift=False):
    third, expected = BRANCHES[case]
    if path_shift:
        expected = PATH_SHIFT_COUNTS[case]
    image, states, count, _, fourths = screen_third(third, prefix=prefix, counter=counter,
                                                   mate_screen=mate_screen, header=header,
                                                   path_shift=path_shift)
    if (count, len(fourths)) != expected:
        raise ValueError(f'The fourth-layer census changed for {case}')
    print(f'{case}. {count:,} fourths pass the count rules. '
          f'{len(fourths):,} pass the mate and omission tests.', flush=True)
    refs = {k: len(atlas) + i for i, k in enumerate(merge_atlas)}
    rejected, opened = finish_fourths(counter, choice_screen, [*atlas, *merge_atlas.values()], refs,
                                      image_lookup(templates, allow_missing=True), image, states, fourths)
    print(f'{case}. Signed cut-four fibers exclude {rejected["first"]:,} by size, '
          f'{rejected["mate"]:,} by mates, and {rejected["choice"]:,} by matching compatibility. '
          f'Ten-real views exclude {rejected["ten-real"]:,}. {len(opened):,} remain.', flush=True)
    if opened:
        raise ValueError(f'A normalized fourth was retained: {opened[0]}')


def replay_family_third(prefix, counter, mate_screen, choice_screen, templates, atlas, mergers, header):
    from n0116_signed_family import RESIDUAL_FOURTHS, THIRD

    image, states, count, _, candidates = screen_third(THIRD, prefix=prefix, counter=counter,
                                                        mate_screen=mate_screen, header=header,
                                                        catalogue_join=True)
    if (count, len(candidates)) != (5_506_702, 4):
        raise ValueError('The fourth matching census changed for the n18-r0116 family')
    refs = {k: len(atlas) + i for i, k in enumerate(mergers)}
    _, opened = finish_fourths(counter, choice_screen, [*atlas, *mergers.values()], refs,
                               image_lookup(templates, allow_missing=True), image, states, candidates)
    if set(opened) != set(RESIDUAL_FOURTHS):
        raise ValueError('The final two n18-r0116 fourth matchings changed')
    print(f'n18-r0116. {count:,} fourth matchings pass the count rules. '
          'Four pass the projected join and two remain after checking additional fibers.', flush=True)


def replay_mate_third(prefix, record, counter, mate_screen, choice_screen, templates, atlas,
                      mergers, header, sixth_templates, sixth_atlas):
    from n0002_signed_mates import merge_template, verify

    third = tuple(map(tuple, record['third']))
    image, states, count, _, fourths = screen_third(third, prefix=prefix, counter=counter,
                                                   mate_screen=mate_screen, header=header,
                                                   catalogue_join=True, path_shift=True)
    if (count, len(fourths)) != (3_266_111, 68):
        raise ValueError('The fourth-matching census changed for the n18-r0002 family')
    refs = {k: len(atlas) + i for i, k in enumerate(mergers)}
    _, opened = finish_fourths(counter, choice_screen, [*atlas, *mergers.values()], refs,
                               image_lookup(templates, allow_missing=True), image, states, fourths)
    fifth = dict(enumerate(zip(templates, atlas, strict=True)))
    fifth.update({refs[k]: (merge_template(k), catalogue) for k, catalogue in mergers.items()})
    covered = verify(prefix, record, fifth, sixth_templates, sixth_atlas)
    if set(opened) != covered:
        raise ValueError('The final six n18-r0002 fourth matchings changed')
    print(f'n18-r0002. {count:,} fourths pass the count rules, {len(fourths)} pass the projected '
          'join, and the shared mate proof excludes the final six.', flush=True)


def replay_size_five_third(third, *, prefix, counter, mate_screen, choice_screen, header, templates, atlas):
    _, states, count, mates, fourths = screen_third(third, prefix=prefix, counter=counter,
                                                    mate_screen=mate_screen, header=header, count_mates=True)
    counts, opened = projected_survivors(choice_screen, atlas, image_lookup(templates, allow_missing=True),
                                        states, fourths)
    return (count, mates, len(fourths), *counts), opened


def size_five_frontier(prefix, *, screen=None):
    image = fastcore.outputs(WIDTH, prefix)
    active = set(fastcore.nonredundant(WIDTH, image))
    _, masks = size_five_counts(prefix, active, augmentable_pairs(image, active), None)
    maximal = (list(maximal_thirds(image, active, masks)) if screen is None
               else screen_maximal_thirds(screen, image, active, masks))
    orbits = list(third_representatives(image, maximal))
    if screen is None:
        pending = []
        for third in orbits:
            used = sum(1 << v for edge in third for v in edge)
            if idle_signed_slice(fastcore.apply_layer(WIDTH, image, third), used) is None:
                pending.append(third)
    else:
        pending = screen_idle_slices(screen, image, orbits)
    return (len(masks), len(maximal), len(orbits), len(pending)), pending


def size_five_replay(prefix, counter, mate_screen, choice_screen, header, templates, atlas, jobs):
    _, pending = size_five_frontier(prefix)
    if len(pending) != 13:
        raise ValueError('The size-five third census changed')
    check = partial(replay_size_five_third, prefix=prefix, counter=counter, mate_screen=mate_screen,
                    choice_screen=choice_screen, header=header, templates=templates, atlas=atlas)
    rows, residual = [], []
    with ProcessPoolExecutor(max_workers=jobs) as pool:
        for third, (counts, opened) in zip(pending, pool.map(check, pending), strict=True):
            print(f'{SIZE_FIVE_CASE} third {third}. Counts {counts}.', flush=True)
            rows.append(counts)
            residual.extend((third, fourth) for fourth in opened)
    totals = tuple(map(sum, zip(*rows, strict=True)))
    if totals != (21_176_211, 2_083_532, 234_724, 73_307, 287, 6, 6):
        raise ValueError(f'The fourth-layer census changed: {totals}')
    count, mates, omissions, *joined = totals
    print(f'{SIZE_FIVE_CASE}. {len(pending)} third representatives. '
          f'{count:,} fourths pass count rules, {mates:,} pass the mate check, '
          f'and {omissions:,} pass the omission check.', flush=True)
    for size, remaining in zip(VIEW_COUNTS, joined, strict=True):
        print(f'{remaining:,} fourths admit a common fifth across up to {size} views.', flush=True)
    return residual


def check_projected_third(third, *, prefix, counter, mate_screen, header):
    _, _, count, _, fourths = screen_third(third, prefix=prefix, counter=counter, mate_screen=mate_screen,
                                           header=header, catalogue_join=True)
    return count, fourths[:1]


def replay_projected_size_five(case, prefix, counter, mate_screen, header, jobs):
    census, pending = size_five_frontier(prefix)
    expected, expected_fourths = SIZE_FIVE_PROJECTED[case]
    if census != expected:
        raise ValueError(f'The size-five census changed for {case}: {census}')
    check = partial(check_projected_third, prefix=prefix, counter=counter, mate_screen=mate_screen,
                    header=header)
    total = 0
    with ProcessPoolExecutor(max_workers=jobs) as pool:
        for third, (count, opened) in zip(pending, pool.map(check, pending), strict=True):
            if opened:
                raise ValueError(f'{case} third {third} retains fourth {opened[0]}')
            total += count
    if total != expected_fourths:
        raise ValueError(f'The fourth-layer census changed for {case}: {total}')
    print(f'{case}. {len(pending)} size-five third representatives and {total:,} fourths. '
          'None has a common projected fifth.', flush=True)


def screen_rich_third(third, archived_families=(), *, prefix, counter, mate_screen, choice_screen, header, templates,
                      atlas, mergers, six_wire_paths=False, augment_fourths=False, retain_fourth=False,
                      sparse_eleven=False, fourth_rewrite_order=None, fourth_symmetries=False,
                      fixed_views=False, fourth_bans=(), fourth_pair_bans=(), fixed_third=False,
                      early_cut_bank=None, saved_fibers=None, checkpoint_dir=None, checkpoint_workers=1,
                      catalogue_join=True):
    image, states, count, _, fourths = screen_third(third, prefix=prefix, counter=counter,
                                                    mate_screen=mate_screen, header=header,
                                                    catalogue_join=catalogue_join, path_shift=not fixed_third,
                                                    rich_slices=True,
                                                    six_wire_paths=six_wire_paths, augment_fourths=augment_fourths,
                                                    retain_fourth=retain_fourth, sparse_eleven=sparse_eleven,
                                                    fourth_rewrite_order=fourth_rewrite_order,
                                                    fourth_symmetries=fourth_symmetries, fixed_views=fixed_views,
                                                    fourth_bans=fourth_bans, fourth_pair_bans=fourth_pair_bans,
                                                    fixed_third=fixed_third, early_cut_bank=early_cut_bank,
                                                    checkpoint_dir=checkpoint_dir,
                                                    checkpoint_workers=checkpoint_workers)
    projected = len(fourths)
    if archived_families:
        from d17_cut_four import screen_fourth_families

        fourths = screen_fourth_families(fourths, archived_families)
    if not fourths and saved_fibers is None:
        return count, projected, []
    refs = {k: len(atlas) + i for i, k in enumerate(mergers)}
    _, residual = finish_fourths(counter, choice_screen, [*atlas, *mergers.values()], refs,
                                 image_lookup(templates, allow_missing=True), image, states, fourths,
                                 saved_fibers=saved_fibers)
    return count, projected, residual


def rich_size_five_thirds(case, prefix, *, screen=None):
    census, pending = size_five_frontier(prefix, screen=screen)
    image = fastcore.outputs(WIDTH, prefix)
    replace = third_replacement(prefix, image)
    augment = joint_third_augmentation(image)
    thirds = [third for third in pending if replace(third) is None and augment(third) is None]
    expected = RICH_SIZE_FIVE_COUNTS.get(case)
    if expected is None or case in RICH_SIZE_FIVE_SIX_WIRE:
        expand = six_wire_third_replacement(prefix, image)
        thirds = [third for third in thirds if expand(third) is None]
    print(f'{case}. Size-five census {census}. {len(thirds)} thirds survive replacements '
          'and paired augmentations.', flush=True)
    if expected is not None:
        expected_census, expected_counts, expected_survivors = expected
        if (census != expected_census or len(thirds) != len(expected_counts)
                or (not thirds and expected_survivors != (0, 0))):
            raise ValueError(f'The rich size-five census changed for {case}')
    return thirds


def replay_rich_size_five(case, prefix, counter, mate_screen, choice_screen, header, templates, atlas,
                          mergers, jobs, *, thirds, archived_families, checkpoint_dir):
    expected = RICH_SIZE_FIVE_COUNTS.get(case)
    full_join = case != 'n18-r0198'
    check = partial(screen_rich_third, prefix=prefix, counter=counter, mate_screen=mate_screen,
                    choice_screen=choice_screen, header=header, templates=templates, atlas=atlas,
                    mergers=mergers, six_wire_paths=True, retain_fourth=True, sparse_eleven=full_join,
                    fourth_rewrite_order='lexicographic', fourth_symmetries=True, fixed_views=True,
                    checkpoint_dir=checkpoint_dir, catalogue_join=full_join)
    residual = []
    counts = []
    proofs = [archived_families.get(third, ()) for third in thirds]
    with ProcessPoolExecutor(max_workers=jobs) as pool:
        for third, families, (count, kept, opened) in zip(thirds, proofs, pool.map(check, thirds, proofs), strict=True):
            replay = 'archived projections and cut-four fibers' if families else 'cut-four fibers'
            print(f'{case} third {third}. {count:,} fourth candidates, {kept:,} projected survivors, '
                  f'{len(opened):,} after checking {replay}.', flush=True)
            residual.extend((third, fourth) for fourth in opened)
            counts.append((count, kept))
    if expected is not None:
        _, expected_counts, expected_survivors = expected
        totals = tuple(count for count, _ in counts)
        survivors = sum(kept for _, kept in counts), len(residual)
        if totals != expected_counts or survivors != expected_survivors:
            raise ValueError(f'The rich size-five projected replay changed for {case}')
        if not residual:
            print(f'{case}. All {sum(expected_counts):,} fourth candidates are excluded.', flush=True)
    return residual


def replay_rich_size_five_cases(cases, prefixes, counter, mate_screen, choice_screen, header, templates, atlas,
                                mergers, token, proof, directory, jobs, checkpoint_dir):
    from d17_cut_four import (
        D17CutBank, double_release_archive, fourth_family_archive, fourth_preimage_archive, screen_fourth_families,
    )
    from r0381_obligation_cover import layers_key

    @cache
    def d17_bank():
        return D17CutBank(directory)

    @cache
    def sixth_catalogues():
        singleton = sum(edge_bits(9)[edge] for edge in SINGLETON_MATCHING)
        records = [*proof['sixth_templates'], (SINGLETON_PREFIX, [singleton])]
        return replay_catalogues(token, records, 3, jobs)

    archived = fourth_family_archive().keys() | fourth_preimage_archive().keys() | double_release_archive().keys()
    for case, thirds in cases.items():
        prefix = prefixes[case]
        root = layers_key(prefix)
        families = {third: d17_bank().checked_fourth_families(fastcore.outputs(WIDTH, (*root, third)), (*root, third))
                    for third in thirds if (*root, third) in archived}
        residual = replay_rich_size_five(case, prefix, counter, mate_screen, choice_screen, header, templates,
                                          atlas, mergers, jobs, thirds=thirds, archived_families=families,
                                          checkpoint_dir=checkpoint_dir)
        if residual and case != 'n18-r0039':
            bank = d17_bank()
            transferred = 0
            remaining = []
            for third, group in groupby(residual, key=lambda pair: pair[0]):
                image = fastcore.outputs(WIDTH, [*prefix, third])
                unproved = [fourth for _, fourth in group]
                if third not in families:
                    equivalent = bank.checked_fourth_families(image, (*prefix, third))
                    checked = screen_fourth_families(unproved, equivalent)
                    transferred += len(unproved) - len(checked)
                    unproved = checked
                if unproved:
                    remaining.extend((third, fourth) for fourth in bank.screen(counter, image, unproved))
            reused = f', including {transferred:,} by transferred archive projections' if transferred else ''
            print(f'{case}. The D(17) bank excludes {len(residual) - len(remaining):,} cut-four images'
                  f'{reused}.', flush=True)
            if remaining:
                replay_sixths(prefix, remaining, counter, choice_screen, templates, atlas, mergers, None, None,
                              rich_slices=True, expected=None, pairwise_mates=True, rank_tail=True,
                              cut_five_bank=bank, sixth_catalogues=sixth_catalogues)
        elif residual:
            records = proof['sixth_templates']
            singleton = sum(edge_bits(9)[edge] for edge in SINGLETON_MATCHING)
            records = [records[10], records[82], (SINGLETON_PREFIX, [singleton])]
            products = tuple((tuple(0 if v in real else 1 if v in positive else -1 for v in range(WIDTH)),
                              pairs) for real, positive, pairs in R0039_SIXTH_PRODUCTS)
            sixth_templates, sixth_atlas = replay_catalogues(token, records, 3, jobs)
            replay_sixths(prefix, residual, counter, choice_screen, templates, atlas, mergers,
                          sixth_templates, sixth_atlas, rich_slices=True, expected=(22, 22, 0),
                          pairwise_mates=True, fixed_sixth_products=products)
        print(f'{case}. The size-five third representatives are excluded.', flush=True)


def enumerate_shifted_fifths(screen, atlas, views, active):
    return enumerate_shifted_fifths_batch(screen, atlas, [(views, active)])[0]


def enumerate_shifted_fifths_batch(screen, atlas, problems):
    if not problems:
        return []
    requests = StringIO()
    requests.write(atlas_header(atlas_key(atlas)))
    deferred = []
    for index, (views, active) in enumerate(problems):
        if not views:
            raise ValueError('No signed view to constrain the fifth matching')
        extra = ()
        if len(views) > VIEW_COUNTS[-1]:
            prioritized = sorted(set(views), key=partial(view_priority, atlas))
            views, extra = prioritized[:VIEW_COUNTS[-1]], prioritized[VIEW_COUNTS[-1]:]
        deferred.append(extra)
        write_bounded_views(requests, index, views, atlas, active)
    result = subprocess.run([str(screen), '--choice-enumerate'], input=requests.getvalue(),
                            text=True, capture_output=True, check=True)
    candidates = read_enumerated_matchings(result.stdout, len(problems), require_match=False)
    bits = edge_bits(WIDTH)
    for index, extra in enumerate(deferred):
        if not extra:
            continue
        domains = []
        for ref, dest in extra:
            scope, rows = lift(*atlas[ref], dest, ambient=WIDTH)
            domains.append((scope, {row for row, _ in rows}))
        surviving = []
        for candidate in candidates[index]:
            mask = sum(bits[edge] for edge in candidate)
            if all((mask & scope) in rows for scope, rows in domains):
                surviving.append(candidate)
        candidates[index] = surviving
    return candidates


def prepare_fifth_problems(prefix, residual, counter, locate, refs, *, rich_slices, fixed_sixth_products, saved_fibers,
                           saved_nine_views=None):
    current_third = None
    for third, fourth in residual:
        if third != current_third:
            image, _, _, states = cut_three(prefix, third, counter, rich_slices=rich_slices)
            sixth_products = tuple((signs, tuple(sorted(pairs))) for signs, pairs, _, _ in states)
            if fixed_sixth_products is not None:
                if not set(fixed_sixth_products).issubset(sixth_products):
                    raise ValueError('A fixed sixth-layer product is absent from the cut-three image')
                sixth_products = fixed_sixth_products
            current_third = third
        output = fastcore.apply_layer(WIDTH, image, fourth)
        fibers = None if saved_fibers is None else saved_fibers.get((third, fourth))
        if fibers is None:
            fibers = list(matching_slices(counter, output, 4, oriented=True))
        extra = list(sorted_pair_views(fibers, refs))
        if None in extra:
            continue
        views = set(extra) | set(signed_views(fourth, states, locate))
        if saved_nine_views is not None:
            views.update(saved_nine_views.get((third, fourth), ()))
        active = shifted_edges(output, fourth)
        yield third, fourth, output, fibers, sixth_products, views, active


def fifth_candidates(counter, screen, atlas, prepared, ten_atlas):
    if ten_atlas is not None:
        from ten_wire_pair_catalogue import mixed_fifths

    while batch := list(islice(prepared, FIFTH_BATCH_SIZE)):
        choices = []
        unresolved = []
        for _, _, output, _, _, views, active in batch:
            fifths = None if ten_atlas is None else mixed_fifths(counter, output, active, views, atlas, ten_atlas)
            if fifths is None:
                unresolved.append((views, active))
            choices.append(fifths)
        enumerated = iter(enumerate_shifted_fifths_batch(screen, atlas, unresolved))
        for problem, fifths in zip(batch, choices, strict=True):
            yield problem, next(enumerated) if fifths is None else fifths, fifths == []


def replay_sixths(prefix, residual, counter, screen, templates, atlas, mergers, sixth_templates, sixth_atlas,
                  *, rich_slices=False, expected=(40, 15, 25), ten_atlas=None, pairwise_mates=False,
                  rank_tail=False, report=True, fixed_sixth_products=None, saved_fibers=None,
                  cut_five_bank=None, sixth_catalogues=None, shared_track_slices=(), fourth_catalogues=None,
                  saved_nine_views=None):
    if cut_five_bank is not None:
        from d17_cut_four import FifthCutFamilies
    if shared_track_slices:
        from d17_cut_four import shared_track_fifths

    locate_fifths = image_lookup(templates, allow_missing=True)
    refs = {k: len(atlas) + i for i, k in enumerate(mergers)}
    fifth_atlas = [*atlas, *mergers.values()]

    @cache
    def sixth_data():
        prefixes, rows = (sixth_templates, sixth_atlas) if sixth_catalogues is None else sixth_catalogues()
        key = atlas_key(rows)
        requests = StringIO()
        requests.write(atlas_header(key))
        return image_lookup(prefixes, allow_missing=True), atlas_mates(key, pairwise=pairwise_mates), rows, requests

    total = isolated = rank_excluded = bank_excluded = family_excluded = shared_track_excluded = 0
    pending = []
    ten_excluded = scope_excluded = catalogue_excluded = 0
    prepared = prepare_fifth_problems(prefix, residual, counter, locate_fifths, refs, rich_slices=rich_slices,
                                      fixed_sixth_products=fixed_sixth_products, saved_fibers=saved_fibers,
                                      saved_nine_views=saved_nine_views)
    for problem, fifths, mixed_excluded in fifth_candidates(counter, screen, fifth_atlas, prepared, ten_atlas):
        third, fourth, output, fibers, sixth_products, _, _ = problem
        ten_excluded += mixed_excluded
        total += len(fifths)
        if shared_track_slices:
            remaining = shared_track_fifths(fourth, fifths, shared_track_slices)
            shared_track_excluded += len(fifths) - len(remaining)
            fifths = remaining
        if cut_five_bank is not None:
            remaining = cut_five_bank.screen_fifths(counter, output, fifths)
            scope_excluded += len(fifths) - len(remaining)
            fifths = remaining
        if fourth_catalogues is not None:
            remaining = fourth_catalogues.fifths(fourth, fifths)
            catalogue_excluded += len(fifths) - len(remaining)
            fifths = remaining
        families = None if cut_five_bank is None else FifthCutFamilies(output, cut_five_bank.recent_fifth_supports)
        for fifth in fifths:
            cut_five = None
            if families is not None:
                if families.covers(fifth):
                    bank_excluded += 1
                    family_excluded += 1
                    continue
                cut_five = fastcore.apply_layer(WIDTH, output, fifth)
                witness = cut_five_bank.fifth_witness(counter, cut_five, widths=(9,))
                if witness is not None:
                    families.learn(fifth, witness, cut_five_bank)
                    bank_excluded += 1
                    continue
            locate_sixths, check_sixth_mates, sixth_rows, requests = sixth_data()
            old_views = (signed_prefix_view([pairs, fourth, fifth], signs, locate_sixths)
                         for signs, pairs in sixth_products)
            extra_views = []
            for real, high, pairs in (fibers if fixed_sixth_products is None else ()):
                signs = tuple(0 if real >> v & 1 else 1 if high >> v & 1 else -1 for v in range(WIDTH))
                extra_views.append(signed_prefix_view([pairs, fifth, ()], signs, locate_sixths))
            constraints = check_sixth_mates((v for v in (*old_views, *extra_views) if v is not None),
                                           include_bans=True)
            if constraints is None:
                isolated += 1
                continue
            checked, banned = constraints
            if cut_five is None:
                cut_five = fastcore.apply_layer(WIDTH, output, fifth)
            if not checked:
                if (cut_five_bank is not None
                        and cut_five_bank.fifth_tail_witness(counter, cut_five, nine_checked=True) is not None):
                    bank_excluded += 1
                    continue
                raise ValueError(f'The fifth {fifth} has no sixth-layer view')
            if rank_tail and rank_sixth_excludes(cut_five, fifth, sixth_rows, checked, banned):
                rank_excluded += 1
                continue
            active = shifted_edges(cut_five, fifth)
            write_bounded_views(requests, len(pending), checked, sixth_rows, active)
            pending.append((third, fourth, fifth))
    opened = bounded_join_flags(screen, sixth_data()[3], len(pending)) if pending else []
    for (third, fourth, fifth), admits_sixth in zip(pending, opened, strict=True):
        if not admits_sixth:
            continue
        if cut_five_bank is not None:
            cut_five = fastcore.outputs(WIDTH, [*prefix, third, fourth, fifth])
            if cut_five_bank.fifth_tail_witness(counter, cut_five, nine_checked=True) is not None:
                bank_excluded += 1
                continue
        raise ValueError(f'Retained fourth and fifth {(fourth, fifth)}')
    joined = len(pending) - sum(opened)
    final = joined + bank_excluded + shared_track_excluded + scope_excluded + catalogue_excluded
    counts = ((total, isolated, rank_excluded, final) if rank_tail else (total, isolated, final))
    if expected is not None and counts != expected:
        raise ValueError('The sixth-layer replay census changed')
    if report:
        if ten_atlas is not None:
            print(f'The mixed ten- and nine-wire join excludes {ten_excluded} fourths.', flush=True)
        rank_result = f', the rank test excludes {rank_excluded},' if rank_tail else ''
        print(f'{total} fifth matchings. The sixth-layer mate test excludes {isolated}{rank_result} '
              f'and the catalogue join excludes {joined}.', flush=True)
        if shared_track_excluded:
            print(f'The D(17) shared-track rule excludes {shared_track_excluded} fifth matchings.', flush=True)
        if scope_excluded:
            print(f'The D(17) cut-four slices exclude {scope_excluded} fifth matchings.', flush=True)
        if catalogue_excluded:
            print(f'The transported D(17) catalogues exclude {catalogue_excluded} fifth matchings.', flush=True)
        if bank_excluded:
            print(f'The D(17) cut-five bank excludes {bank_excluded} further fifth matchings, '
                  f'{family_excluded} through previously checked projections.', flush=True)
    return counts


def replay_rich_seven(case, prefix, counter, mate_screen, choice_screen, header, templates, atlas,
                      token, proof, jobs):
    residual = []
    options = {}
    if case == 'n18-r0169':
        options = dict(six_wire_paths=True, retain_fourth=True, sparse_eleven=True,
                       fourth_rewrite_order='lexicographic', fourth_symmetries=True, fixed_views=True)
    for third, expected_count, expected_kept in RICH_SEVEN_EXAMPLES[case]:
        _, _, count, _, opened = screen_third(third, prefix=prefix, counter=counter,
                                               mate_screen=mate_screen, header=header, path_shift=True,
                                               rich_slices=True, catalogue_join=True, **options)
        if (count, len(opened)) != (expected_count, expected_kept):
            raise ValueError(f'{case}: the seven-comparison replay changed')
        print(f'{case} third {third}. {count:,} fourth candidates and {len(opened)} projected survivors.',
              flush=True)
        residual.extend((third, fourth) for fourth in opened)
    if not residual:
        return
    if case == 'n18-r0116':
        from n0116_nine_wire_joins import checked_n0116_fourths

        proven, joins = checked_n0116_fourths(prefix, residual, templates, atlas)
        if proven != set(residual):
            raise ValueError(f'{case}: some projected fourths lack a checked catalogue obstruction')
        print(f'{case}. {joins} signed nine-wire joins close all {len(proven)} projected fourths.', flush=True)
        return
    mergers = {k: merge_catalogue(token, k, jobs)[:2] for k in (3, 4)}
    records = [proof['sixth_templates'][ref] for ref in RICH_SEVEN_SIXTH_REFS[case]]
    sixth_templates, sixth_atlas = replay_catalogues(token, records, 3, jobs)
    replay_sixths(prefix, residual, counter, choice_screen, templates, atlas, mergers,
                  sixth_templates, sixth_atlas, rich_slices=True, pairwise_mates=True, expected=(14, 14, 0))


def verify_r0002_path_count(prefix, third, counter, mate_screen, header):
    image, ordinary, fibers, _ = cut_three(prefix, third, counter, rich_slices=True)
    legal, scopes = fourth_scopes(prefix, third, image, ordinary, fibers)
    pairs = sorted(set(fourth_path_conflicts(prefix, third, legal)))
    proofs = list(six_wire_path_replacements(prefix, third, legal, pairs))
    at_two = fastcore.outputs(WIDTH, prefix)
    for fourth, old_third, new_third, new_fourth in proofs:
        larger = tuple(edge for edge in third if edge not in old_third) + new_third
        original = set(fastcore.apply_layer(WIDTH, image, fourth))
        replacement = fastcore.apply_layer(WIDTH, fastcore.apply_layer(WIDTH, at_two, larger), new_fourth)
        if len(larger) != len(third) + 1 or not original.issuperset(replacement):
            raise ValueError('A six-wire path replacement failed on the full image')
    triples = sorted({fourth for fourth, *_ in proofs})
    before, _ = screen_fourths(mate_screen, header, (), legal, scopes, conflicts=pairs, count_only=True)
    after, _ = screen_fourths(mate_screen, header, (), legal, scopes, conflicts=pairs,
                              path_triples=triples, count_only=True)
    if (len(triples), before, after) != (23, 5_637_020, 5_567_432):
        raise ValueError('The six-wire path census changed')
    print(f'{len(triples)} six-wire path patterns exclude {before - after:,} of {before:,} fourths.', flush=True)


def replay_r0002_last_third(prefix, counter, mate_screen, choice_screen, header, templates, atlas,
                            mergers, token, proof, jobs):
    third = R0002_LAST_THIRD
    verify_r0002_path_count(prefix, third, counter, mate_screen, header)
    count, kept, opened = screen_rich_third(third, prefix=prefix, counter=counter,
                                           mate_screen=mate_screen, choice_screen=choice_screen,
                                           header=header, templates=templates, atlas=atlas, mergers=mergers,
                                           six_wire_paths=True)
    if (count, kept, len(opened)) != (5_567_432, 40, 2):
        raise ValueError('The last n18-r0002 size-five census changed')
    print(f'n18-r0002 third {third}. {count:,} fourth candidates, {kept:,} projected survivors, '
          f'{len(opened)} after checking cut-four fibers.', flush=True)
    records = [proof['sixth_templates'][ref] for ref in R0002_LAST_SIXTH_REFS]
    sixth_templates, sixth_atlas = replay_catalogues(token, records, 3, jobs)
    replay_sixths(prefix, [(third, fourth) for fourth in opened], counter, choice_screen,
                  templates, atlas, mergers, sixth_templates, sixth_atlas,
                  rich_slices=True, expected=(2, 2, 0))


def replay_r0002_six_third(prefix, counter, mate_screen, choice_screen, header, templates, atlas, mergers):
    count, kept, opened = screen_rich_third(R0002_SIX_THIRD, prefix=prefix, counter=counter,
                                           mate_screen=mate_screen, choice_screen=choice_screen,
                                           header=header, templates=templates, atlas=atlas, mergers=mergers,
                                           six_wire_paths=True, augment_fourths=True)
    if (count, kept, len(opened)) != (1_710_808, 12, 0):
        raise ValueError('The n18-r0002 six-comparison replay changed')
    print(f'n18-r0002. {count:,} fourths pass the structural rules, {kept} pass the projected '
          'fifth test, and extra cut-four products exclude all twelve.', flush=True)


def replay_r0002_dense_six_third(prefix, counter, mate_screen, choice_screen, header, templates, atlas,
                                 mergers, token, proof, jobs):
    from ten_wire_pair_catalogue import five_pair_catalogue

    third = R0002_DENSE_SIX_THIRD
    count, kept, opened = screen_rich_third(third, prefix=prefix, counter=counter,
                                           mate_screen=mate_screen, choice_screen=choice_screen,
                                           header=header, templates=templates, atlas=atlas, mergers=mergers,
                                           six_wire_paths=True)
    if (count, kept, len(opened)) != (2_365_686, 582, 165):
        raise ValueError('The dense n18-r0002 six-comparison replay changed')
    print(f'n18-r0002. {count:,} fourth candidates, {kept} projected survivors, and '
          f'{len(opened)} after additional cut-four views.', flush=True)
    ten_atlas = five_pair_catalogue(token, mergers[4], jobs)
    records = [proof['sixth_templates'][ref] for ref in R0002_DENSE_SIXTH_REFS]
    sixth_templates, sixth_atlas = replay_catalogues(token, records, 3, jobs)
    replay_sixths(prefix, [(third, fourth) for fourth in opened], counter, choice_screen, templates, atlas, mergers,
                  sixth_templates, sixth_atlas, rich_slices=True, ten_atlas=ten_atlas, expected=(6_544, 6_544, 0))


def replay_r0040_sixth_basis(prefix, third, fourth, counter, screen, templates, atlas, mergers,
                             sixth_templates, sixth_atlas):
    from n0116_signed_family import signed_product

    image, _, _, states = cut_three(prefix, third, counter)
    output = fastcore.apply_layer(WIDTH, image, fourth)
    fibers = matching_slices(counter, output, 4, oriented=True)
    refs = {k: len(atlas) + i for i, k in enumerate(mergers)}
    views = set(sorted_pair_views(fibers, refs))
    if None in views:
        raise ValueError('The n18-r0040 fourth admitted a noncompletable cut-four view')
    views.update(signed_views(fourth, states, image_lookup(templates, allow_missing=True)))
    fifths = enumerate_shifted_fifths(screen, [*atlas, *mergers.values()], views, shifted_edges(output, fourth))
    products = (
        ((3, 6, 7, 9, 11, 13, 14, 15, 16), (10, 12, 17), ((11, 13),)),
        ((3, 6, 7, 9, 11, 13, 14, 16, 17), (10, 12), ((11, 13), (16, 17))),
        ((3, 4, 5, 9, 10, 11, 14, 15, 16), (6, 7, 12, 13, 17), ((4, 5), (9, 10))),
    )
    checked = [(pairs, signed_product(image, real, positive, pairs)[1]) for real, positive, pairs in products]
    locate = image_lookup(sixth_templates, allow_missing=True)
    isolate_six = mate_constraints(sixth_atlas, isolated_wire=6)
    isolate_four = mate_constraints(sixth_atlas, isolated_wire=4)
    groups = Counter()
    for fifth in fifths:
        common, second, third_view = (signed_prefix_view((pairs, fourth, fifth), signs, locate)
                                      for pairs, signs in checked)
        if common is not None and second is not None and isolate_six((common, second)) is None:
            groups[6] += 1
        elif common is not None and third_view is not None and isolate_four((common, third_view)) is None:
            groups[4] += 1
        else:
            raise ValueError(f'The n18-r0040 sixth-layer views did not exclude fifth {fifth}')
    if groups != {6: 31, 4: 12}:
        raise ValueError('The n18-r0040 fifth census changed')
    print('Three signed views exclude the 43 fifths by isolating wire 6 in 31 and wire 4 in 12.', flush=True)


def replay_r0040_six_pilots(prefix, counter, mate_screen, choice_screen, header, templates, atlas,
                            mergers, token, proof, jobs):
    examples = (
        (((0, 15), (1, 13), (2, 12), (3, 7), (4, 17), (6, 10)), 508_370, 0, ()),
        (((0, 16), (1, 11), (2, 15), (4, 14), (5, 9), (6, 8)), 1_268_566, 0, ()),
        (((0, 11), (1, 9), (2, 14), (4, 5), (6, 12), (8, 15)), 1_150_437, 2, (
            ((0, 4), (1, 17), (2, 8), (3, 14), (5, 13), (6, 10), (7, 12), (9, 11), (15, 16)),
        )),
    )
    screen = partial(screen_rich_third, prefix=prefix, counter=counter, mate_screen=mate_screen,
                     choice_screen=choice_screen, header=header, templates=templates, atlas=atlas,
                     mergers=mergers, six_wire_paths=True, retain_fourth=True, sparse_eleven=True,
                     fourth_rewrite_order='mask', fourth_symmetries=True, fixed_views=True)
    with ProcessPoolExecutor(max_workers=jobs) as pool:
        results = pool.map(screen, (third for third, *_ in examples))
        for (third, count, kept, expected), (actual, projected, opened) in zip(examples, results, strict=True):
            if (actual, projected, tuple(opened)) != (count, kept, expected):
                raise ValueError(f'The n18-r0040 fourth census changed for {third}')
            print(f'n18-r0040 third {third}. {count:,} canonical fourths and '
                  f'{len(opened)} after checking cut-four fibers.', flush=True)

    records = [proof['sixth_templates'][ref] for ref in (57, 78, 79)]
    sixth_templates, sixth_atlas = replay_catalogues(token, records, 3, jobs)
    third, _, _, (fourth,) = examples[-1]
    replay_r0040_sixth_basis(prefix, third, fourth, counter, choice_screen, templates, atlas, mergers,
                             sixth_templates, sixth_atlas)


def verify_fourth_augmentation_census(prefixes, counter, mate_screen):
    cases = (
        ('n18-r0002', R0002_LAST_THIRD, (23, 66, 5_567_432, 5_171_428, 5_138_268)),
        ('n18-r0002', R0002_SIX_THIRD, (48, 100, 1_837_268, 1_719_994, 1_710_808)),
        ('n18-r0116', RICH_SEVEN_EXAMPLES['n18-r0116'][-1][0], (47, 145, 6_903_221, 6_690_979, 6_658_597)),
    )
    empty_atlas = '1\n0 1 0\n0\n'
    for case, third, expected in cases:
        prefix = prefixes[case]
        image, ordinary, fibers, _ = cut_three(prefix, third, counter, rich_slices=True)
        legal, scopes = fourth_scopes(prefix, third, image, ordinary, fibers)
        pairs = sorted(set(fourth_path_conflicts(prefix, third, legal)))
        triples = sorted({fourth for fourth, *_ in six_wire_path_replacements(prefix, third, legal, pairs)})
        rules = fourth_augmentation_rules(image, legal, set(pairs))
        singles = [rule for rule in rules if len(rule[1]) == 1]
        counts = [screen_fourths(mate_screen, empty_atlas, (), legal, scopes, conflicts=pairs,
                                path_triples=triples, augmentations=rule_set, count_only=True)[0]
                  for rule_set in ((), singles, rules)]
        if (len(singles), len(rules), *counts) != expected:
            raise ValueError(f'{case}: the conditional fourth augmentation census changed')
        print(f'{case} third {third}. Fourth counts after zero, one, or two trigger comparisons {counts}.',
              flush=True)


def fourth_rewrite_counts(sample, *, prefix, counter, mate_screen):
    third, expected = sample
    image, ordinary, fibers, _ = cut_three(prefix, third, counter, rich_slices=True)
    legal, scopes = fourth_scopes(prefix, third, image, ordinary, fibers)
    pairs = set(fourth_path_conflicts(prefix, third, legal))
    triples = sorted({fourth for fourth, *_ in six_wire_path_replacements(prefix, third, legal, pairs)})
    singles, doubles = retained_fourth_additions(image, third, legal, pairs)
    legal, scopes, pairs, triples = restrict_fourth_constraints(legal, scopes, pairs, triples, singles, doubles)
    rewrites = list(fourth_order_replacements(prefix, third, legal, order='lexicographic'))
    at_two = fastcore.outputs(WIDTH, prefix)
    for fourth, old_third, new_third, new_fourth, permutation in rewrites:
        earlier = tuple(sorted((set(third) - set(old_third)) | set(new_third)))
        if len(earlier) != len(third) or earlier >= third:
            raise ValueError('A four-wire rewrite did not lower the third matching')
        original = set(fastcore.apply_layer(WIDTH, image, fourth))
        updated = fastcore.apply_layer(WIDTH, fastcore.apply_layer(WIDTH, at_two, earlier), new_fourth)
        order = tuple(permutation.get(v, v) for v in range(WIDTH))
        if not original.issuperset(relabel_word(word, order) for word in updated):
            raise ValueError('A four-wire rewrite failed inclusion on the full image')
    cycles = set(pairs) | {fourth for fourth, *_ in rewrites if len(fourth) == 2}
    kept_triples = [triple for triple in triples if not any(pair in cycles for pair in combinations(triple, 2))]
    idle = sorted(set(fourth_idle_rewrite_rules(rewrites, legal)))
    counts = tuple(screen_fourths(mate_screen, '1\n0 1 0\n0\n', (), legal, scopes, conflicts=conflicts,
                                  path_triples=paths, augmentations=rules, count_only=True)[0]
                   for conflicts, paths, rules in ((pairs, triples, ()), (sorted(cycles), kept_triples, ()),
                                                    (sorted(cycles), kept_triples, idle)))
    if counts != expected:
        raise ValueError(f'The four-wire rewrite census changed for {third}: {counts}')
    return third, counts


def verify_fourth_rewrite_census(prefix, counter, mate_screen, jobs):
    samples = (
        (((0, 4), (1, 5), (2, 10), (3, 14), (6, 16), (8, 12), (9, 13)), (672_980, 637_453, 616_782)),
        (((0, 4), (1, 5), (2, 8), (6, 9), (10, 12), (11, 13), (14, 16)), (849_538, 812_150, 795_610)),
        (((0, 1), (2, 4), (3, 5), (6, 10), (8, 12), (9, 13), (14, 16)), (1_825_799, 1_741_822, 1_710_594)),
        (((0, 1), (2, 4), (3, 5), (6, 16), (8, 12), (9, 14), (10, 13)), (2_336_111, 2_303_442, 2_299_620)),
        (((0, 4), (1, 5), (2, 8), (3, 10), (6, 14), (9, 12), (13, 16)), (1_507_281, 1_482_274, 1_468_003)),
        (((0, 1), (2, 4), (5, 16), (6, 10), (7, 14), (8, 12), (9, 13)), (3_016_334, 2_934_985, 2_895_692)),
        (((0, 1), (2, 4), (3, 17), (6, 8), (7, 12), (10, 14), (11, 15)), (3_842_695, 3_762_442, 3_721_533)),
        (((0, 1), (2, 6), (3, 7), (4, 8), (10, 14), (11, 15), (12, 17)), (2_197_811, 2_124_797, 2_086_244)),
    )
    check = partial(fourth_rewrite_counts, prefix=prefix, counter=counter, mate_screen=mate_screen)
    with ProcessPoolExecutor(max_workers=jobs) as pool:
        for third, counts in pool.map(check, samples):
            print(f'n18-r0381 third {third}. Fourth counts before rewrites, after cycles and after paths {counts}.',
                  flush=True)


def verify_fixed_view_routes(mate_screen):
    header = '1\n1 1 1\n1\n0 0 0 0 1 2 3 4 5 6 7 8\n'
    chosen = ((1, 3), (4, 5), (6, 7), (8, 9))
    moving = (0, 10)
    legal = {*chosen, moving}
    bits = edge_bits(WIDTH)
    scopes = [(bits[edge], 1) for edge in chosen]
    left = None, (), tuple(range(9)), {}
    dest = (0, 2, 1, *range(3, 9))
    right = None, (), dest, {moving: (0, 0, 10 + WIDTH)}
    static = None, (), dest, {}
    _, opened = screen_fourths(mate_screen, header, (left, right), legal, scopes,
                               catalogue_join=True, fixed_views=True)
    if opened != [tuple(sorted((*chosen, moving)))]:
        raise ValueError('An extension that routes a real wire was lost')
    count, opened = screen_fourths(mate_screen, header, (left, static), legal, scopes,
                                    catalogue_join=True, fixed_views=True)
    if count or opened:
        raise ValueError('A fixed-view contradiction left a fourth extension')

    with TemporaryDirectory(prefix='d18-fourth-resume-') as temporary:
        directory = Path(temporary)
        legal = {(0, 1), (2, 3), (4, 5), (0, 2), (1, 3), (5, 6)}
        scopes = [(bits[0, 1] | bits[0, 2], 1)]
        options = dict(catalogue_join=True, one_hit_scopes=(bits[4, 5] | bits[5, 6],))
        expected = screen_fourths(mate_screen, header, (), legal, scopes, **options)
        result = screen_fourths(mate_screen, header, (), legal, scopes, checkpoint_dir=directory,
                                checkpoint_workers=2, **options)
        if result != expected:
            raise ValueError('Partitioning changed the fourth search')
        journal, = directory.glob('*.jsonl')
        records = journal.read_bytes().splitlines(keepends=True)
        if len(records) < 2 or not expected[1]:
            raise ValueError('The resume control did not exercise multiple nonempty search paths')
        journal.write_bytes(b''.join(records[::2]) + b'[1')
        result = screen_fourths(mate_screen, header, (), legal, scopes, checkpoint_dir=directory,
                                checkpoint_workers=3, **options)
        if result != expected or len(journal.read_bytes().splitlines()) != len(records):
            raise ValueError('Resuming from a partial journal changed the fourth search')
        if screen_fourths(mate_screen, header, (), legal, scopes, checkpoint_dir=directory, **options) != expected:
            raise ValueError('A serial replay could not reuse the parallel journal')


def replay_r0381_small_basis(prefix, counter, mate_screen, header):
    samples = (
        (((0, 4), (1, 5), (2, 8), (6, 9), (10, 12), (11, 13), (14, 16)),
         (((3, 7, 8, 9, 12, 13, 14, 15, 17), (16,), ((14, 17),)),), 147_255),
        (((0, 4), (1, 5), (2, 10), (3, 14), (6, 16), (8, 12), (9, 13)),
         (
             ((3, 4, 5, 6, 10, 11, 13, 15, 17), (7, 14, 16), ((6, 17), (13, 15))),
             ((0, 1, 2, 4, 6, 11, 13, 15, 17), (3, 5, 7, 10, 14, 16), ((0, 4), (6, 17), (13, 15))),
         ), 102_774),
    )
    for third, products, expected in samples:
        _, states, count, _, opened = screen_third(
            third, prefix=prefix, counter=counter, mate_screen=mate_screen, header=header,
            catalogue_join=True, path_shift=True, six_wire_paths=True, retain_fourth=True,
            fourth_rewrite_order='lexicographic', fourth_symmetries=True, signed_products=products,
        )
        if len(states) != 32 + len(products) or count != expected or opened:
            raise ValueError(f'The small signed basis did not close n18-r0381 third {third}')
        print(f'n18-r0381 third {third}. {len(states)} signed views exclude all {count:,} canonical fourths.',
              flush=True)


def replay_r0381_dense_thirds(size, prefix, counter, mate_screen, choice_screen, header, templates, atlas,
                             mergers, jobs, *, fixed_views=False):
    seven = ((0, 4), (1, 5), (2, 10), (3, 14), (6, 16), (8, 12), (9, 13))
    eight = ((0, 4), (1, 5), (2, 8), (3, 9), (6, 10), (7, 11), (12, 17), (14, 16))
    by_size = {
        7: (
            (seven, (79_159, 0, 0)),
            (((0, 4), (1, 5), (2, 8), (6, 9), (10, 12), (11, 13), (14, 16)), (101_575, 0, 0)),
            (((0, 1), (2, 4), (3, 5), (6, 10), (8, 12), (9, 13), (14, 16)), (428_055, 0, 0)),
            (((0, 4), (1, 6), (2, 8), (5, 10), (9, 12), (13, 16), (14, 17)), (652_049, 0, 0)),
        ),
        8: (
            (((0, 6), (1, 10), (2, 12), (3, 16), (4, 11), (7, 13), (8, 14), (15, 17)), (6_222_882, 0, 0)),
            (((0, 1), (2, 6), (3, 10), (4, 11), (5, 17), (8, 12), (9, 14), (13, 16)), (13_589_264, 0, 0)),
            (((0, 1), (2, 4), (3, 10), (5, 11), (6, 8), (7, 9), (12, 17), (14, 16)), (2_334_901, 0, 0)),
            (eight, (21_646, 19, 19)),
        ),
    }
    samples = ((seven, (48_924, 0, 0)), (eight, (19_316, 19, 19))) if fixed_views else by_size[size]
    if fixed_views:
        verify_fixed_view_routes(mate_screen)
    check = partial(screen_rich_third, prefix=prefix, counter=counter, mate_screen=mate_screen,
                    choice_screen=choice_screen, header=header, templates=templates, atlas=atlas,
                    mergers=mergers, six_wire_paths=True, retain_fourth=True, sparse_eleven=True,
                    fourth_rewrite_order='lexicographic', fourth_symmetries=True, fixed_views=fixed_views)
    residual = []
    with ProcessPoolExecutor(max_workers=jobs) as pool:
        for (third, expected), (count, projected, remaining) in zip(
                samples, pool.map(check, (third for third, _ in samples)), strict=True):
            if (count, projected, len(remaining)) != expected:
                raise ValueError(f'The n18-r0381 dense replay changed for {third}')
            residual.extend((third, fourth) for fourth in remaining)
            print(f'n18-r0381 third {third}. {count:,} canonical fourths, {projected} projected survivors, '
                  f'and {len(remaining)} after cut-four views.',
                  flush=True)
    return residual


def r0381_transfer_prohibitions(prefix, third, legal, choices, *, pairs=False, extra_third_block=False):
    cut_two = fastcore.outputs(WIDTH, prefix)
    banned = set()
    for choice in choices:
        alternative = diamond_prefix(choice)
        if fastcore.outputs(WIDTH, alternative) != cut_two:
            raise ValueError('A fourth-transfer prefix changed the cut-two image')
        transfer = earlier_fourth_replacements(alternative, 'n18-r0381', target_case='n18-r0169',
                                                pairs=pairs, extra_third_block=extra_third_block)
        banned.update(transfer(third, legal))
    return banned


def replay_r0381_fourth_transfers(prefix, counter, mate_screen, choice_screen, header, templates, atlas, mergers,
                                 token, proof, jobs):
    third = ((0, 4), (1, 5), (2, 8), (3, 9), (6, 12), (7, 13), (10, 14), (11, 15))
    image = fastcore.outputs(WIDTH, [*prefix, third])
    transfer = earlier_fourth_replacements(prefix, 'n18-r0381', target_case='n18-r0169')
    proofs = transfer(third, shifted_edges(image, third))
    if len(proofs) != 16:
        raise ValueError('The n18-r0381 fourth transfer census changed')
    check = partial(screen_rich_third, prefix=prefix, counter=counter, mate_screen=mate_screen,
                    choice_screen=choice_screen, header=header, templates=templates, atlas=atlas,
                    mergers=mergers, six_wire_paths=True, retain_fourth=True, sparse_eleven=True,
                    fourth_rewrite_order='lexicographic', fourth_symmetries=True, fixed_views=True)
    before = check(third)
    after = check(third, fourth_bans=tuple(proofs))
    if before != (15_164, 0, []) or after != (5_560, 0, []):
        raise ValueError('The n18-r0381 fourth-transfer counts changed')
    print('Sixteen earlier-start transfers reduce the fourth census from 15,164 to 5,560. '
          'The projected fifth test rejects all remaining fourths.', flush=True)

    samples = (
        (((0, 4), (1, 10), (2, 16), (5, 17), (6, 12), (7, 13), (8, 14), (9, 15)),
         {(1, 2), (2, 10), (12, 17), (13, 17)}, 657_827),
        (((0, 1), (2, 4), (3, 16), (5, 17), (6, 8), (7, 12), (10, 14), (11, 15)),
         {(1, 3), (8, 17), (12, 17)}, 2_008_617),
        (((0, 4), (1, 10), (2, 12), (3, 13), (5, 17), (6, 8), (7, 9), (11, 14), (15, 16)),
         {(2, 15), (3, 15), (8, 17), (9, 17)}, 872_359),
        (((0, 4), (1, 5), (2, 8), (6, 14), (7, 15), (9, 12), (10, 16), (13, 17)),
         {(2, 10), (8, 10)}, 445_849),
    )
    for third, expected_bans, count in samples:
        image = fastcore.outputs(WIDTH, [*prefix, third])
        bans = r0381_transfer_prohibitions(prefix, third, shifted_edges(image, third), ((0, 0, 0, 0), (2, 2, 2, 2)))
        if bans != expected_bans:
            raise ValueError(f'The retained fourth-transfer census changed for {third}')
        if check(third, fourth_bans=tuple(sorted(bans))) != (count, 0, []):
            raise ValueError(f'The retained fourth-transfer replay changed for {third}')
        print(f'Third {third}. {len(bans)} earlier-start prohibitions leave {count:,} fourth candidates. '
              'The projected fifth test rejects all of them.', flush=True)

    sixth_samples = (
        (((0, 1), (2, 4), (3, 16), (6, 10), (7, 11), (8, 14), (9, 15), (12, 17)),
         {(1, 3), (14, 17), (15, 17)}, (1_323_942, 8, 7), (8, 87, 130), (297, 297, 0)),
        (((0, 1), (2, 4), (3, 5), (6, 8), (7, 16), (10, 14), (11, 15), (12, 17)),
         {(2, 7), (3, 7)}, (1_798_340, 7, 3), (8, 78), (13, 13, 0)),
        (((0, 4), (1, 5), (2, 8), (3, 12), (6, 9), (7, 16), (10, 14), (11, 15), (13, 17)),
         set(), (1_204_808, 16, 14), (1, 8, 10, 13, 51, 60, 78, 92, 105, 118, 119), (49, 43, 6)),
        (((0, 1), (2, 4), (3, 16), (5, 8), (6, 14), (7, 15), (9, 17), (10, 12), (11, 13)),
         {(1, 3), (12, 17), (13, 17)}, (1_729_729, 3, 3), (79, 87), (4, 4, 0)),
    )
    refs = sorted({ref for _, _, _, indices, _ in sixth_samples for ref in indices})
    sixth_templates, sixth_atlas = replay_catalogues(token, [proof['sixth_templates'][i] for i in refs], 3, jobs)
    for third, expected_bans, counts, indices, fifths in sixth_samples:
        image = fastcore.outputs(WIDTH, [*prefix, third])
        bans = r0381_transfer_prohibitions(prefix, third, shifted_edges(image, third), ((0, 0, 0, 0), (2, 2, 2, 2)))
        count, projected, residual = check(third, fourth_bans=tuple(sorted(bans)))
        if bans != expected_bans or (count, projected, len(residual)) != counts:
            raise ValueError(f'The retained fourth-transfer replay changed for {third}')
        positions = [refs.index(i) for i in indices]
        print(f'Third {third}. {count:,} fourth candidates, {projected} projected survivors, '
              f'and {len(residual)} after cut-four views.', flush=True)
        replay_sixths(prefix, [(third, fourth) for fourth in residual], counter, choice_screen, templates, atlas,
                      mergers, [sixth_templates[i] for i in positions], [sixth_atlas[i] for i in positions],
                      rich_slices=True, expected=fifths, pairwise_mates=True)


def verify_r0381_retained_third_rewrites(prefix, counter, mate_screen):
    at_two = fastcore.outputs(WIDTH, prefix)
    samples = (
        (((0, 1), (2, 4), (3, 16), (6, 10), (7, 11), (8, 14), (9, 15), (12, 17)),
         {(1, 3), (14, 17), (15, 17)}, {(4, 5), (13, 17)}, (1_634_861, 1_533_387)),
        (((0, 1), (2, 4), (3, 5), (6, 8), (7, 9), (10, 12), (11, 16), (13, 17), (14, 15)),
         {(6, 11), (7, 11), (14, 17)}, {(2, 5), (3, 4), (6, 9), (7, 8)}, (8_048_959, 6_762_005)),
    )
    choices = ((0, 0, 0, 0), (2, 2, 2, 2))
    for third, previous, expected_bans, expected_counts in samples:
        image, ordinary, fibers, _ = cut_three(prefix, third, counter, rich_slices=True)
        legal, scopes = fourth_scopes(prefix, third, image, ordinary, fibers)
        earlier_bans = r0381_transfer_prohibitions(prefix, third, legal, choices)
        rewrite = fourth_conditioned_third_replacements(prefix, at_two, earlier=len(third) == 9)
        bans = set(rewrite(third, legal - earlier_bans))
        if earlier_bans != previous or bans != expected_bans:
            raise ValueError(f'The retained-fourth rewrite census changed for {third}')

        conflicts = set(fourth_path_conflicts(prefix, third, legal))
        rewrites = list(fourth_order_replacements(prefix, third, legal, order='lexicographic'))
        conflicts.update(fourth for fourth, *_ in rewrites if len(fourth) == 2)
        triples = sorted({fourth for fourth, *_ in six_wire_path_replacements(prefix, third, legal, conflicts)})
        singles, doubles = retained_fourth_additions(image, third, legal, conflicts)
        legal, scopes, conflicts, triples = restrict_fourth_constraints(
            legal, scopes, sorted(conflicts), triples, singles, doubles)
        orders = cut_three_symmetry_orders(image)
        counts = []
        for forbidden in (earlier_bans, earlier_bans | bans):
            banned, banned_pairs = transport_fourth_bans(forbidden, (), orders)
            active, tests, pairs, paths = restrict_fourth_constraints(
                legal, scopes, conflicts, triples, banned, banned_pairs)
            idle = sorted(set(fourth_idle_rewrite_rules(rewrites, active)))
            total, _ = screen_fourths(mate_screen, '1\n0 1 0\n0\n', (), active, tests, conflicts=pairs,
                                      path_triples=paths, augmentations=idle, symmetries=orders, count_only=True)
            counts.append(total)
        if tuple(counts) != expected_counts:
            raise ValueError(f'The retained-fourth structural counts changed for {third}: {counts}')
        print(f'{len(third)} third comparisons. {len(bans)} new fourth prohibitions reduce '
              f'{counts[0]:,} candidates to {counts[1]:,}.', flush=True)


def replay_r0381_fourth_pairs(prefix, counter, mate_screen, choice_screen, header, templates, atlas,
                              mergers, token, proof, jobs):
    third = ((0, 4), (1, 5), (2, 8), (3, 9), (6, 12), (7, 16), (10, 14), (11, 15), (13, 17))
    image, ordinary, fibers, _ = cut_three(prefix, third, counter, rich_slices=True)
    legal, scopes = fourth_scopes(prefix, third, image, ordinary, fibers)
    pairs = r0381_transfer_prohibitions(prefix, third, legal, ((0, 0, 0, 0), (2, 2, 2, 2)), pairs=True)

    orders = cut_three_symmetry_orders(image)
    _, banned_pairs = transport_fourth_bans((), pairs, orders)
    if (len(pairs), len(banned_pairs)) != (14, 18):
        raise ValueError('The paired fourth-transfer census changed')
    conflicts = fourth_path_conflicts(prefix, third, legal)
    counts = []
    for additional in ((), banned_pairs):
        active, tests, pairs_for_screen, _ = restrict_fourth_constraints(legal, scopes, conflicts, (), {}, additional)
        count, _ = screen_fourths(mate_screen, header, (), active, tests, conflicts=pairs_for_screen,
                                  symmetries=orders, count_only=True)
        counts.append(count)
    if counts != [284_997, 263_371]:
        raise ValueError('The paired fourth-transfer structural counts changed')
    print(f'Paired transfers reduce the structural fourth count from {counts[0]:,} to {counts[1]:,}.', flush=True)

    count, projected, residual = screen_rich_third(
        third, prefix=prefix, counter=counter, mate_screen=mate_screen, choice_screen=choice_screen,
        header=header, templates=templates, atlas=atlas, mergers=mergers, six_wire_paths=True,
        retain_fourth=True, sparse_eleven=True, fourth_rewrite_order='lexicographic',
        fourth_symmetries=True, fixed_views=True, fourth_pair_bans=tuple(sorted(pairs)))
    if (count, projected, len(residual)) != (204_229, 8, 8):
        raise ValueError('The paired-transfer projected counts changed')
    print(f'{count:,} fourth candidates enter the projected test. {len(residual)} survive.', flush=True)
    records = [proof['sixth_templates'][ref] for ref in (5, 8, 10, 35, 64, 78, 92)]
    sixth_templates, sixth_atlas = replay_catalogues(token, records, 3, jobs)
    replay_sixths(prefix, [(third, fourth) for fourth in residual], counter, choice_screen, templates, atlas,
                  mergers, sixth_templates, sixth_atlas, rich_slices=True, expected=(12, 8, 4), pairwise_mates=True)


def verify_r0381_expanded_fourth_pairs(prefix, counter, mate_screen):
    third = ((0, 4), (1, 5), (2, 8), (3, 9), (6, 14), (7, 15), (10, 12), (11, 16), (13, 17))
    image, ordinary, fibers, _ = cut_three(prefix, third, counter, rich_slices=True)
    legal, scopes = fourth_scopes(prefix, third, image, ordinary, fibers)
    choices = ((0, 0, 0, 0), (2, 2, 2, 2))
    singles = r0381_transfer_prohibitions(prefix, third, legal, choices)
    original = r0381_transfer_prohibitions(prefix, third, legal, choices, pairs=True)
    expanded = r0381_transfer_prohibitions(prefix, third, legal, choices, pairs=True, extra_third_block=True)
    if not original <= expanded or (len(singles), len(original), len(expanded)) != (2, 30, 101):
        raise ValueError('The expanded paired-transfer census changed')

    orders = cut_three_symmetry_orders(image)
    conflicts = fourth_path_conflicts(prefix, third, legal)
    empty_atlas = '1\n0 1 0\n0\n'
    counts = []
    for forbidden in (original, expanded):
        banned, banned_pairs = transport_fourth_bans(singles, forbidden, orders)
        active, tests, pairs, _ = restrict_fourth_constraints(legal, scopes, conflicts, (), banned, banned_pairs)
        count, _ = screen_fourths(mate_screen, empty_atlas, (), active, tests, conflicts=pairs,
                                  symmetries=orders, count_only=True)
        counts.append(count)
    if counts != [376_453, 375_016]:
        raise ValueError('The expanded paired-transfer structural counts changed')
    print('An extra third comparator adds 71 paired transfers and reduces the structural fourth census '
          'from 376,453 to 375,016.', flush=True)
    return third, tuple(sorted(singles)), tuple(sorted(expanded))


def replay_r0381_expanded_fourth_suffix(prefix, counter, mate_screen, choice_screen, header, templates, atlas,
                                        mergers, token, proof, jobs, transfers):
    third, singles, pairs = transfers
    count, projected, residual = screen_rich_third(
        third, prefix=prefix, counter=counter, mate_screen=mate_screen, choice_screen=choice_screen,
        header=header, templates=templates, atlas=atlas, mergers=mergers, six_wire_paths=True,
        retain_fourth=True, sparse_eleven=True, fourth_rewrite_order='lexicographic',
        fourth_symmetries=True, fixed_views=True, fourth_bans=singles, fourth_pair_bans=pairs)
    if (count, projected, len(residual)) != (282_236, 97, 84):
        raise ValueError('The expanded paired-transfer projected counts changed')
    print(f'{count:,} fourth candidates enter the projected test. {len(residual)} survive the fifth-layer tests.',
          flush=True)
    sixth_templates, sixth_atlas = replay_catalogues(token, proof['sixth_templates'], 3, jobs)
    replay_sixths(prefix, [(third, fourth) for fourth in residual], counter, choice_screen, templates, atlas,
                  mergers, sixth_templates, sixth_atlas, rich_slices=True, expected=(1_552, 1_540, 12),
                  pairwise_mates=True)


def replay_r0381_rank_suffix(prefix, residual, counter, screen, templates, atlas, mergers,
                            sixth_templates, sixth_atlas, jobs, expected):
    check = partial(replay_sixths, prefix, counter=counter, screen=screen, templates=templates,
                    atlas=atlas, mergers=mergers, sixth_templates=sixth_templates, sixth_atlas=sixth_atlas,
                    rich_slices=True, rank_tail=True, expected=None, report=False)
    batches = [residual[i:i + 64] for i in range(0, len(residual), 64)]
    counts = (0, 0, 0, 0)
    if batches:
        with ProcessPoolExecutor(max_workers=jobs) as pool:
            results = list(pool.map(check, batches))
        counts = tuple(sum(column) for column in zip(*results, strict=True))
    if counts != expected:
        raise ValueError(f'The rank suffix census changed to {counts}')
    total, mates, rank, join_count = counts
    print(f'{total:,} fifth matchings. The mate test excludes {mates:,}, the rank test excludes {rank:,}, '
          f'and the catalogue join excludes {join_count:,}.', flush=True)


def replay_r0381_fourth_rank(prefix, counter, mate_screen, choice_screen, header, templates, atlas,
                            mergers, token, proof, jobs):
    cases = (
        (((0, 1), (2, 4), (3, 5), (6, 8), (7, 16), (9, 17), (10, 12), (11, 13), (14, 15)),
         (4, 59, 4, 10), (3_396_926, 696, 621), (11_495, 11_491, 4, 0)),
        (((0, 2), (1, 6), (3, 7), (4, 10), (5, 17), (8, 12), (9, 13), (11, 16), (14, 15)),
         (0, 12, 0, 14), (3_816_122, 2_412, 1_227), (28_253, 27_731, 522, 0)),
        (((0, 1), (2, 4), (3, 5), (6, 8), (7, 9), (10, 12), (11, 16), (13, 17), (14, 15)),
         (3, 0, 3, 0), (7_779_361, 1_376, 1_256), (25_332, 25_027, 305, 0)),
        (((0, 1), (2, 4), (3, 16), (5, 17), (6, 10), (7, 14), (8, 12), (9, 13)),
         None, (2_415_006, 1, 1), (2, 2, 0, 0)),
        (((0, 1), (2, 4), (3, 16), (6, 8), (7, 9), (10, 14), (11, 15), (12, 17)),
         None, (1_689_598, 26, 16), (324, 324, 0, 0)),
        (((0, 1), (2, 6), (3, 7), (4, 10), (5, 17), (8, 12), (9, 13), (14, 16)),
         None, (2_263_098, 40, 22), (297, 296, 1, 0)),
        (((0, 1), (2, 4), (3, 16), (5, 10), (6, 14), (7, 15), (8, 17), (11, 12)),
         (3, 0, 3, 0), (3_232_054, 0, 0), (0, 0, 0, 0)),
        (((0, 1), (2, 4), (3, 5), (6, 10), (7, 16), (8, 14), (11, 15), (12, 17)),
         (3, 0, 3, 0), (5_150_428, 0, 0), (0, 0, 0, 0)),
        (((0, 1), (2, 6), (3, 16), (4, 10), (7, 11), (8, 14), (9, 15), (12, 17)),
         (3, 0, 3, 0), (5_110_346, 5, 3), (5, 5, 0, 0)),
        (((0, 1), (2, 4), (3, 16), (6, 10), (7, 11), (8, 12), (13, 17), (14, 15)),
         (2, 0, 2, 0), (8_100_335, 1, 1), (2, 2, 0, 0)),
        (((0, 1), (2, 4), (3, 5), (6, 8), (9, 12), (10, 16), (13, 17), (14, 15)),
         (3, 0, 3, 0), (9_568_520, 2, 2), (9, 9, 0, 0)),
        (((0, 1), (2, 6), (3, 16), (4, 8), (5, 17), (7, 12), (10, 14), (11, 15)),
         (2, 0, 2, 0), (2_719_979, 0, 0), (0, 0, 0, 0)),
        (((0, 1), (2, 6), (3, 7), (4, 8), (5, 17), (9, 12), (10, 13), (14, 16)),
         (2, 0, 2, 0), (4_594_713, 0, 0), (0, 0, 0, 0)),
        (((0, 4), (1, 5), (2, 8), (3, 14), (6, 15), (9, 12), (10, 16), (13, 17)),
         (2, 0, 2, 0), (1_275_112, 0, 0), (0, 0, 0, 0)),
        (((0, 4), (1, 6), (2, 8), (3, 9), (7, 14), (10, 15), (11, 16), (12, 17)),
         (2, 0, 2, 0), (1_973_663, 0, 0), (0, 0, 0, 0)),
        (((0, 1), (2, 6), (3, 16), (4, 10), (5, 11), (7, 14), (8, 15), (12, 17)),
         (2, 0, 2, 0), (4_203_329, 0, 0), (0, 0, 0, 0)),
        (((0, 1), (2, 4), (3, 6), (5, 8), (7, 16), (10, 14), (11, 15), (12, 17)),
         (1, 0, 1, 0), (4_496_051, 0, 0), (0, 0, 0, 0)),
        (((0, 1), (2, 6), (3, 7), (4, 10), (8, 17), (11, 14), (12, 13), (15, 16)),
         (2, 0, 2, 0), (9_269_893, 5, 3), (22, 22, 0, 0)),
        (((0, 1), (2, 4), (3, 10), (5, 17), (6, 7), (8, 12), (9, 13), (14, 16)),
         (1, 0, 1, 0), (9_296_961, 7, 7), (25, 25, 0, 0)),
        (((0, 1), (2, 4), (3, 10), (6, 14), (7, 15), (8, 9), (11, 16), (12, 17)),
         (1, 0, 1, 0), (9_660_940, 7, 0), (0, 0, 0, 0)),
    )
    choices = ((0, 0, 0, 0), (2, 2, 2, 2))
    singleton = sum(edge_bits(9)[edge] for edge in SINGLETON_MATCHING)
    records = [*proof['sixth_templates'], (SINGLETON_PREFIX, [singleton])]
    sixth_templates, sixth_atlas = replay_catalogues(token, records, 3, jobs)
    for third, transfers, fourth_counts, fifth_counts in cases:
        banned, useful = (), ()
        if transfers is not None:
            _, pair_count, _, _ = transfers
            image, ordinary, fibers, _ = cut_three(prefix, third, counter, rich_slices=True)
            legal, _ = fourth_scopes(prefix, third, image, ordinary, fibers)
            singles = r0381_transfer_prohibitions(prefix, third, legal, choices)
            pairs = r0381_transfer_prohibitions(prefix, third, legal, choices, pairs=True) if pair_count else ()
            banned, banned_pairs = transport_fourth_bans(singles, pairs, cut_three_symmetry_orders(image))
            useful = tuple(sorted(pair for pair in banned_pairs if all(edge not in banned for edge in pair)))
            if (len(singles), len(pairs), len(banned), len(useful)) != transfers:
                raise ValueError(f'The fourth transfer census changed for third {third}')
        count, projected, residual = screen_rich_third(
            third, prefix=prefix, counter=counter, mate_screen=mate_screen, choice_screen=choice_screen,
            header=header, templates=templates, atlas=atlas, mergers=mergers, six_wire_paths=True,
            retain_fourth=True, sparse_eleven=True, fourth_rewrite_order='lexicographic',
            fourth_symmetries=True, fixed_views=True, fourth_bans=tuple(banned), fourth_pair_bans=useful)
        if (count, projected, len(residual)) != fourth_counts:
            raise ValueError(f'The projected fourth census changed for third {third}')
        print(f'Third {third}. {count:,} fourth candidates enter the projected test. {projected:,} pass and '
              f'{len(residual):,} survive the cut-four fibers.', flush=True)
        replay_r0381_rank_suffix(prefix, [(third, fourth) for fourth in residual], counter, choice_screen,
                                templates, atlas, mergers, sixth_templates, sixth_atlas, jobs, fifth_counts)


def r0169_six_basis(third, *, prefix, counter, mate_screen, header):
    products = {
        ((0, 15), (1, 13), (2, 12), (4, 10), (5, 9), (6, 8)): (
            ((3, 4, 6, 9, 11, 12, 14, 16, 17), (7, 8, 10), ((6, 11),)),
        ),
        ((0, 10), (1, 9), (2, 15), (4, 13), (5, 12), (6, 8)): (
            ((3, 7, 8, 9, 10, 12, 13, 15, 17), (11, 14, 16), ((9, 10), (12, 17))),
        ),
        ((0, 15), (1, 10), (2, 13), (4, 9), (5, 8), (6, 12)): (
            ((3, 7, 9, 10, 12, 13, 14, 16, 17), (11,), ((9, 10),)),
            ((3, 7, 8, 10, 12, 13, 14, 16, 17), (11,), ((8, 10),)),
        ),
    }.get(third, ())
    _, states, count, _, opened = screen_third(
        third, prefix=prefix, counter=counter, mate_screen=mate_screen, header=header,
        catalogue_join=True, path_shift=True, six_wire_paths=True, retain_fourth=True,
        fourth_rewrite_order='mask', fourth_symmetries=True, signed_products=products,
    )
    if len(states) != 16 + len(products) or opened:
        raise ValueError(f'n18-r0169 third {third} failed its small signed replay')
    return len(states), count


def replay_r0169_size_six(prefix, counter, mate_screen, header, jobs):
    case = 'n18-r0169'
    image = fastcore.outputs(WIDTH, prefix)
    active = fastcore.nonredundant(WIDTH, image)
    if maximum_idle_size(augmentable_pairs(image, active)) != 6:
        raise ValueError(f'The {case} static idle bound changed')
    _, labelled, orbits, maximal, thirds = six_frontier({'case_id': case, 'layers': prefix})
    if (labelled, orbits, maximal, len(thirds)) != (71_232, 33, 32, 32):
        raise ValueError(f'The {case} size-six census changed')
    replace_four = earlier_cover_replacement(prefix, case)
    replace_six = earlier_cover_replacement(prefix, case, width=6)
    transferred = Counter()
    retained = []
    for third in thirds:
        if proof := replace_four(third) or replace_six(third):
            transferred[proof[0]] += 1
        else:
            retained.append(third)
    if transferred != {'n18-r0040': 8, 'n18-r0089': 1, 'n18-r0127': 1}:
        raise ValueError(f'The {case} earlier-start transfers changed')
    print(f'{case}. Transfers to earlier starts {dict(sorted(transferred.items()))}.', flush=True)
    check = partial(r0169_six_basis, prefix=prefix, counter=counter, mate_screen=mate_screen, header=header)
    total = 0
    basis_sizes = Counter()
    with ProcessPoolExecutor(max_workers=jobs) as pool:
        for third, (views, count) in zip(retained, pool.map(check, retained), strict=True):
            total += count
            basis_sizes[views] += 1
            print(f'{case} third {third}. {views} signed views exclude all {count:,} canonical fourths.', flush=True)
    if total != 3_337_234 or basis_sizes != {16: 19, 17: 2, 18: 1}:
        raise ValueError(f'The {case} fourth census changed')
    print(f'{case}. All {len(retained)} retained thirds excluded across {total:,} canonical fourths.', flush=True)


def r0379_six_frontier(prefix):
    image = fastcore.outputs(WIDTH, prefix)
    active = fastcore.nonredundant(WIDTH, image)
    if maximum_idle_size(augmentable_pairs(image, active)) != 6:
        raise ValueError('The n18-r0379 static idle bound changed')
    _, labelled, orbits, maximal, thirds = six_frontier({'case_id': 'n18-r0379', 'layers': prefix})
    if (labelled, orbits, maximal, len(thirds)) != (10_844, 399, 360, 360):
        raise ValueError('The n18-r0379 size-six census changed')
    return thirds


def verify_r0379_retained_additions(prefix, counter, mate_screen):
    thirds = r0379_six_frontier(prefix)
    empty_atlas = '1\n0 1 0\n0\n'
    for i, expected in R0379_SIX_SAMPLES.items():
        third = thirds[i]
        image, ordinary, fibers, _ = cut_three(prefix, third, counter, rich_slices=True)
        legal, scopes = fourth_scopes(prefix, third, image, ordinary, fibers)
        pairs = sorted(set(fourth_path_conflicts(prefix, third, legal)))
        triples = sorted({fourth for fourth, *_ in six_wire_path_replacements(prefix, third, legal, pairs)})
        singles, doubles = retained_fourth_additions(image, third, legal, set(pairs))
        witnesses = [((edge,), added) for edge, added in singles.items()] + list(doubles.items())
        for fourth, (a, b) in witnesses:
            edge = tuple(sorted((a, b)))
            added = fastcore.apply_layer(WIDTH, image, (edge,))
            if a > b:
                order = list(range(WIDTH))
                order[a], order[b] = b, a
                added = {relabel_word(word, order) for word in added}
            original = set(fastcore.apply_layer(WIDTH, image, fourth))
            updated = fastcore.apply_layer(WIDTH, added, fourth)
            if set(added) <= set(image) or not original.issuperset(updated):
                raise ValueError(f'The retained fourth {fourth} failed to allow the added comparison {(a, b)}')
        counts = []
        for forbidden, forbidden_pairs in (({}, {}), (singles, {}), (singles, doubles)):
            active, bounds, pair_rules, triple_rules = restrict_fourth_constraints(
                legal, scopes, pairs, triples, forbidden, forbidden_pairs)
            counts.append(screen_fourths(mate_screen, empty_atlas, (), active, bounds, conflicts=pair_rules,
                                         path_triples=triple_rules, count_only=True)[0])
        if tuple(counts) != expected:
            raise ValueError(f'The retained-fourth census changed for n18-r0379 third {third}')
        print(f'n18-r0379 third {third}. Fourth counts after retaining one or two comparisons {counts}.',
              flush=True)


def replay_r0379_size_six(prefix, counter, mate_screen, choice_screen, header, templates, atlas, mergers,
                          token, proof, jobs):
    thirds = r0379_six_frontier(prefix)
    check = partial(screen_rich_third, prefix=prefix, counter=counter, mate_screen=mate_screen,
                    choice_screen=choice_screen, header=header, templates=templates, atlas=atlas, mergers=mergers,
                    six_wire_paths=True, retain_fourth=True, sparse_eleven=True)
    remaining = []
    total = 0
    with ProcessPoolExecutor(max_workers=jobs) as pool:
        for third, (count, kept, opened) in zip(thirds, pool.map(check, thirds), strict=True):
            print(f'n18-r0379 third {third}. {count:,} fourth candidates, {kept:,} projected survivors, '
                  f'{len(opened):,} after cut-four views.', flush=True)
            total += count
            remaining.extend((third, fourth) for fourth in opened)
    if remaining:
        sixth_templates, sixth_atlas = replay_catalogues(token, proof['sixth_templates'], 3, jobs)
        replay_sixths(prefix, remaining, counter, choice_screen, templates, atlas, mergers,
                      sixth_templates, sixth_atlas, rich_slices=True, expected=None)
    print(f'n18-r0379. All {len(thirds)} six-comparison thirds excluded across {total:,} fourth candidates.',
          flush=True)


def read_fixed_third(path):
    return fixed_third_layers(json.loads(path.read_text()))


def fixed_third_layers(raw):
    if not isinstance(raw, list) or len(raw) != 3:
        raise ValueError('Expected three layers in the fixed prefix')
    layers = []
    for layer in raw:
        if not isinstance(layer, list) or any(
            not isinstance(edge, list) or len(edge) != 2
            or any(type(wire) is not int for wire in edge) or not 0 <= edge[0] < edge[1] < WIDTH
            for edge in layer
        ):
            raise ValueError('Each fixed layer must contain ascending comparisons on the 18 wires')
        if len({wire for edge in layer for wire in edge}) != 2 * len(layer):
            raise ValueError('A fixed layer repeats a wire')
        layers.append(tuple(sorted(map(tuple, layer))))
    return layers[:2], layers[2]


def fixed_third_receipt_directory(directory, proof_sha256):
    """Share completed seven-layer exclusions under the same proof implementation."""
    from d17_cut_four import (
        ALTERNATE_CUTS, ARCHIVE, CUTS, DOUBLE_RELEASE_PROOF, EXCEPTIONAL_COVER, EXTRA_CUTS, FOURTH_COMPATIBILITY,
    )
    from d17_catalogue_families import PROOF as CATALOGUE_FAMILY_PROOF
    from d17_catalogue_preimages import PROOF as CATALOGUE_PREIMAGE_PROOF
    from d17_initial_catalogue_transfers import ARCHIVES as INITIAL_CATALOGUE_PREIMAGE_PROOFS
    from d17_initial_catalogues import CATALOGUES as INITIAL_CATALOGUES
    from d17_residual_replay import ALTERNATE_CATALOGUES
    from nine_wire_catalogue_families import PROOF as NINE_CATALOGUE_FAMILY_PROOF
    from nine_wire_catalogue_transfers import PROOF as NINE_CATALOGUE_TRANSFER_PROOF

    proof_inputs = (
        Path(__file__), HERE / 'r0381_obligation_cover.py', HERE / 'r0381_third_cover.py',
        HERE / 'signed_fourth_cover.py', HERE / 'r0381_block_merger.py', HERE / 'r0381_sparse_thirds.py',
        HERE / 'd17_cut_four.py', HERE / 'half_blind_fifth.py', HERE / 'ten_real_merger.py',
        HERE / 'nine_wire_merge_atlas.py', HERE / 'nine_wire_two_layer.py', HERE / 'rank_activity.py',
        HERE / 'two_run_connectivity.py', HERE / 'two_layer_cover.py', HERE / 'two_layer_topology.py',
        HERE / 'two_layer_path_shift.py', HERE / 'matching_catalogue_join.hpp',
        HERE / 'signed_mate_screen.cpp', HERE / 'matching_atlas_screen.cpp', HERE / 'nine_real_fibers.cpp',
        HAND / 'tokcore2.c', HAND / 'diamond_block_replay.py', HAND / 'diamond_slice_search.c',
        HAND / 'diamond_slice_discover.py', HAND / 'component_clauses.py', HAND / 'prefix_compression.py',
        HAND / 'd17_fifth_intersection.py', HAND / 'd17_fourth_compatibility.py', HAND / 'd17_residual_replay.py',
        HAND / 'diamond_slice_replay.py', HAND / 'diamond_classes.py', HAND / 'late_layer_rules.py',
        HAND.parent / 'fastcore.c', HAND.parent / 'fastcore.py',
        ARCHIVE, CUTS, ALTERNATE_CUTS, EXTRA_CUTS, EXCEPTIONAL_COVER, FOURTH_COMPATIBILITY, DOUBLE_RELEASE_PROOF,
        HERE / 'd17_catalogue_families.py', CATALOGUE_FAMILY_PROOF, ALTERNATE_CATALOGUES,
        HERE / 'd17_catalogue_preimages.py', CATALOGUE_PREIMAGE_PROOF,
        HERE / 'd17_initial_catalogue_transfers.py', *INITIAL_CATALOGUE_PREIMAGE_PROOFS,
        HAND / 'd17_initial_catalogues.py', INITIAL_CATALOGUES,
        HERE / 'd17_mixed_catalogues.py', HERE / 'nine_wire_catalogue_inclusions.py',
        HERE / 'nine_wire_catalogue_families.py', NINE_CATALOGUE_FAMILY_PROOF,
        HERE / 'nine_wire_catalogue_transfers.py', NINE_CATALOGUE_TRANSFER_PROOF,
    )
    identity = sha256(f'fixed-third-v1 18 7 {proof_sha256}'.encode())
    for path in proof_inputs:
        identity.update(sha256(path.read_bytes()).digest())
    return directory / 'fixed-thirds' / identity.hexdigest()


def load_fixed_third_receipts(directory):
    keys = {}
    names = {}
    for path in sorted(directory.glob('*.json')):
        data = path.read_bytes()
        if sha256(data).hexdigest() != path.stem:
            continue
        raw, key = json.loads(data)
        prefix, third = fixed_third_layers(raw)
        layers = (*prefix, third)
        if (not isinstance(key, list) or len(key) != 2
                or any(type(word) is not int or word < 0 for word in key)):
            raise ValueError('Invalid image key in a completed fixed-third receipt')
        keys[layers] = tuple(key)
        names[layers] = f'completed fixed-third receipt {path.stem[:12]}'
    return keys, names


def save_fixed_third_receipt(directory, layers):
    from r0381_obligation_cover import image_keys

    data = (json.dumps((layers, image_keys((layers,))[layers])) + '\n').encode()
    directory.mkdir(parents=True, exist_ok=True)
    with NamedTemporaryFile(dir=directory, delete=False) as stream:
        temporary = Path(stream.name)
        try:
            stream.write(data)
            stream.close()
            temporary.replace(directory / (sha256(data).hexdigest() + '.json'))
        finally:
            temporary.unlink(missing_ok=True)


def r0381_fixed_transfer(prefixes, *, requested=None):
    from r0381_obligation_cover import layers_key, map_image, third_image

    name = 'n18-r0169-shared-transfer'
    case, third, _ = FIXED_THIRD_LEMMAS[name]
    target = (*layers_key(prefixes[case]), third)
    prefix = layers_key(prefixes['n18-r0381'])
    sources = (
        (((0, 4), (1, 5), (2, 8), (6, 9), (10, 12), (11, 13), (14, 16)), (16, 17), 3_716),
        (((0, 4), (1, 5), (2, 8), (6, 9), (10, 12), (11, 13), (14, 16), (15, 17)), (15, 16), 3_232),
    )
    proved = {}
    for source, (a, b), size in sources:
        layers = (*prefix, source)
        if requested is not None and layers not in requested:
            continue
        order = list(range(WIDTH))
        order[a], order[b] = order[b], order[a]
        target_image, image = third_image(target), third_image(layers)
        if ((len(target_image), len(image)) != (2_874, size)
                or not map_image(target_image, tuple(order), False) < image):
            raise ValueError('The fixed n18-r0169 target does not embed in both n18-r0381 thirds')
        proved[layers] = name
    return proved


def fixed_tail_context(prefix, third, counter, choice_screen, templates, atlas, mergers, cut_bank,
                       early_cuts, proof_sha256):
    inputs = [Path(counter), Path(choice_screen)]
    if cut_bank is not None:
        from d17_cut_four import ALTERNATE_CUTS, ARCHIVE, CUTS, EXCEPTIONAL_COVER, EXTRA_CUTS, FOURTH_COMPATIBILITY

        inputs += [Path(cut_bank.search_source), ARCHIVE, CUTS, ALTERNATE_CUTS, EXTRA_CUTS,
                   EXCEPTIONAL_COVER, FOURTH_COMPATIBILITY]
    # Change the version if a proof-rule change invalidates existing suffix receipts.
    data = ('d18-fixed-fourth-tail-v1', proof_sha256, prefix, third, templates, atlas, list(mergers.items()),
            early_cuts, [sha256(path.read_bytes()).hexdigest() for path in inputs])
    return sha256(json.dumps(data).encode())


def checked_tail_counts(after_views, counts, fourth_count):
    if (type(after_views) is not int or not 0 <= after_views <= fourth_count
            or not isinstance(counts, (list, tuple)) or len(counts) != 4
            or any(type(count) is not int or count < 0 for count in counts)
            or counts[0] != sum(counts[1:]) or (not after_views and counts[0])):
        raise ValueError('Invalid fixed-fourth tail proof counts')
    return after_views, counts


def replay_tail_receipt(directory, context, fourths, check, *, prior_contexts=()):
    from fcntl import LOCK_EX, LOCK_SH, flock

    data = json.dumps(fourths).encode()

    def key_for(origin):
        key = origin.copy()
        key.update(data)
        return key.hexdigest()

    current = key_for(context)
    prior = tuple(key_for(origin) for origin in prior_contexts)
    # All compatible versions contend for the same batch. Earlier workers may
    # still lock only their receipt, so also wait for any receipt they opened.
    with (directory / ((prior[0] if prior else current) + '.lock')).open('ab') as lock:
        flock(lock, LOCK_EX)
        for key in prior:
            try:
                with (directory / (key + '.jsonl')).open('rb') as receipt:
                    flock(receipt, LOCK_SH)
                    saved = receipt.read()
            except FileNotFoundError:
                continue
            if saved.endswith(b'\n'):
                after_views, counts = json.loads(saved)
                return *checked_tail_counts(after_views, counts, len(fourths)), True

        with (directory / (current + '.jsonl')).open('a+b') as receipt:
            flock(receipt, LOCK_EX)
            receipt.seek(0)
            saved = receipt.read()
            if saved.endswith(b'\n'):
                after_views, counts = json.loads(saved)
                return *checked_tail_counts(after_views, counts, len(fourths)), True
            after_views, counts = check(fourths)
            checked_tail_counts(after_views, counts, len(fourths))
            receipt.truncate(0)
            receipt.write((json.dumps((after_views, counts)) + '\n').encode())
            return after_views, counts, False


def replay_tail_chunks(fourths, directory, context, check, *, prior_contexts=()):
    if len(fourths) <= 2 * BATCH_SIZE:
        return check(fourths)
    after_views = 0
    totals = [0, 0, 0, 0]
    for start in range(0, len(fourths), 2 * BATCH_SIZE):
        batch = fourths[start:start + 2 * BATCH_SIZE]
        size, counts, _ = replay_tail_receipt(directory, context, batch, check, prior_contexts=prior_contexts)
        after_views += size
        totals = [old + new for old, new in zip(totals, counts, strict=True)]
    return after_views, totals


def prepare_tail_partition_worker(directory, context, check, prior_contexts):
    global tail_partition_replay
    tail_partition_replay = partial(replay_tail_receipt, directory, context, prior_contexts=prior_contexts,
                                    check=partial(replay_tail_chunks, directory=directory,
                                                  context=context, check=check, prior_contexts=prior_contexts))


def check_tail_partition(partition):
    index, fourths = partition
    return index, len(fourths), *tail_partition_replay(fourths)


def replay_tail_partitions(directory, context, fourths, check, *, workers, prior_contexts=()):
    workers = min(workers, len(fourths))
    if workers <= 1 or 'fork' not in get_all_start_methods():
        replay = partial(replay_tail_receipt, directory, context, prior_contexts=prior_contexts,
                         check=partial(replay_tail_chunks, directory=directory,
                                       context=context, check=check, prior_contexts=prior_contexts))
        for index, batch in fourths:
            yield index, len(batch), *replay(batch)
        return
    with ProcessPoolExecutor(max_workers=workers, mp_context=get_context('fork'),
                             initializer=prepare_tail_partition_worker,
                             initargs=(directory, context, check, prior_contexts)) as pool:
        futures = [pool.submit(check_tail_partition, partition) for partition in fourths]
        for future in as_completed(futures):
            yield future.result()


def replay_fixed_fourths(prefix, third, counter, choice_screen, templates, atlas, mergers,
                         sixth_catalogues, cut_bank, early_cuts, image, states, fourths, *, report,
                         fourth_families=None, fourth_catalogues=None, mixed_catalogues=None, nine_inclusions=None,
                         nine_preimages=None):
    saved_fibers = {}
    saved_nine_views = {} if nine_inclusions is not None or nine_preimages is not None else None
    start = monotonic()
    if fourth_families is None and cut_bank is not None:
        fourth_families = cut_bank.checked_fourth_families(image, (*prefix, third))
    if fourth_families:
        from d17_cut_four import screen_fourth_families

        survivors = screen_fourth_families(fourths, fourth_families)
        if report:
            print(f'Checked D(17) families exclude {len(fourths) - len(survivors):,} fourths.', flush=True)
        fourths = survivors
    locate = image_lookup(templates, allow_missing=True)
    if mixed_catalogues is not None:
        fourths = list(fourths)
        selected, requests = mixed_catalogues.requests(fourths, states, locate, max_views=VIEW_COUNTS[-1])
        if selected:
            flags = bounded_join_flags(mixed_catalogues.binary, requests, len(selected))
            rejected = {fourth for fourth, allowed in zip(selected, flags, strict=True) if not allowed}
            fourths = [fourth for fourth in fourths if fourth not in rejected]
            if report:
                print(f'The early mixed-catalogue join excludes {len(rejected):,} '
                      f'of {len(selected):,} fourths.', flush=True)
    refs = {k: len(atlas) + i for i, k in enumerate(mergers)}
    _, residual = finish_fourths(counter, choice_screen, [*atlas, *mergers.values()], refs, locate, image, states, fourths,
                                 saved_fibers=saved_fibers, nine_inclusions=nine_inclusions,
                                 nine_preimages=nine_preimages, saved_nine_views=saved_nine_views)
    if report:
        print(f'{len(residual):,} fourth matchings after cut-four views in {monotonic() - start:.1f}s.',
              flush=True)
    remaining = residual
    shared_track_slices = ()
    if cut_bank is not None and residual:
        before = cut_bank.reused
        start = monotonic()
        remaining = cut_bank.screen(counter, image, residual)
        if report:
            print(f'The D(17) bank excludes {len(residual) - len(remaining):,} fourths. '
                  f'{cut_bank.reused - before:,} use previously checked maps. '
                  f'{len(remaining):,} remain after {monotonic() - start:.1f}s.', flush=True)
        if remaining and early_cuts:
            shared_track_slices = cut_bank.hard_slices(counter, image)
    fifth_counts = (0, 0, 0, 0)
    if remaining:
        start = monotonic()
        fifth_counts = replay_sixths(
            prefix, [(third, fourth) for fourth in remaining], counter, choice_screen, templates, atlas,
            mergers, None, None, rich_slices=True, rank_tail=True, expected=None,
            saved_fibers={(third, fourth): saved_fibers[fourth] for fourth in remaining if fourth in saved_fibers},
            cut_five_bank=cut_bank, sixth_catalogues=sixth_catalogues, shared_track_slices=shared_track_slices,
            fourth_catalogues=fourth_catalogues, report=report,
            saved_nine_views={(third, fourth): views for fourth, views in saved_nine_views.items()}
            if saved_nine_views else None,
        )
        if report:
            print(f'The fifth and sixth tests took {monotonic() - start:.1f}s.', flush=True)
    return len(residual), fifth_counts


def replay_fixed_third(prefix, third, counter, mate_screen, choice_screen, header, templates, atlas, mergers,
                       sixth_catalogues, cut_bank=None, early_cuts=False, checkpoint_dir=None,
                       checkpoint_workers=1, *, proof_sha256=None, snapshot=False, family_screen=None,
                       mixed_catalogue_directory=None):
    partitioned = checkpoint_dir is not None and proof_sha256 is not None
    if snapshot and not partitioned:
        raise ValueError('A fourth snapshot requires a checkpoint directory and proof identity')
    start = monotonic()
    native_families = ()
    if family_screen is not None and cut_bank is not None:
        image, _, _, _ = cut_three(prefix, third, counter, rich_slices=True)
        native_families = cut_bank.checked_fourth_families(image, (*prefix, third))
    image, states, count, _, fourths = screen_third(
        third, prefix=prefix, counter=counter, mate_screen=mate_screen, header=header,
        catalogue_join=True, rich_slices=True, sparse_eleven=True,
        fourth_symmetries=True, fixed_views=True, fixed_third=True,
        early_cut_bank=cut_bank if early_cuts else None, checkpoint_dir=checkpoint_dir,
        checkpoint_workers=checkpoint_workers, partitioned=partitioned, snapshot=snapshot,
        family_screen=family_screen, fourth_families=native_families,
    )
    families = () if cut_bank is None else cut_bank.checked_fourth_families(image, (*prefix, third))
    if families:
        projections = sum(len(forbidden) for _, forbidden in families)
        print(f'{projections:,} checked D(17) fourth projections on {len(families)} signed fibers.', flush=True)
    fourth_catalogues = None
    mixed_catalogues = None
    nine_inclusions = None
    nine_preimages = None
    nine_family_count = 0
    nine_transfer_count = 0
    preimage_count = 0
    initial_count = 0
    if cut_bank is not None and early_cuts:
        from d17_catalogue_families import catalogue_families
        from d17_catalogue_preimages import extend_catalogue_families
        from d17_initial_catalogue_transfers import extend_initial_catalogues

        layers = (*prefix, third)
        fourth_catalogues, preimage_count = extend_catalogue_families(
            image, layers, catalogue_families(image, layers),
        )
        if preimage_count:
            print(f'{preimage_count:,} checked placements of D(17) catalogue preimages.', flush=True)
        fourth_catalogues, initial_count = extend_initial_catalogues(image, layers, fourth_catalogues)
        if initial_count:
            print(f'{initial_count:,} checked transfers of the initial D(17) catalogues.', flush=True)
        if mixed_catalogue_directory is not None:
            from d17_mixed_catalogues import MixedCatalogueScreen, compile_mixed_screen
            from nine_wire_catalogue_families import extend_nine_catalogue_families
            from nine_wire_catalogue_inclusions import NineWireCatalogueInclusions
            from nine_wire_catalogue_transfers import transported_nine_records

            nine_inclusions = NineWireCatalogueInclusions(cut_bank.search, counter, templates, atlas)
            transferred = transported_nine_records(layers)
            placed_nine, nine_family_count = extend_nine_catalogue_families(
                image, layers, None, templates, atlas, transferred=transferred,
            )
            nine_transfer_count = len(transferred)
            if fourth_catalogues is not None or placed_nine is not None:
                binary = compile_mixed_screen(mixed_catalogue_directory)
                fifth_atlas = [*atlas, *mergers.values()]
                if fourth_catalogues is not None:
                    mixed_catalogues = MixedCatalogueScreen(binary, fifth_atlas, fourth_catalogues)
                if placed_nine is not None:
                    print(f'{nine_family_count:,} checked nine-wire catalogue preimages at cut three, '
                          f'{nine_transfer_count:,} transferred.', flush=True)
                    nine_preimages = MixedCatalogueScreen(binary, fifth_atlas, placed_nine)
                    nine_preimages.reference_ids.update((ref, -ref - 1) for ref in placed_nine.rows if ref < 0)
    check = partial(replay_fixed_fourths, prefix, third, counter, choice_screen, templates, atlas, mergers,
                    sixth_catalogues, cut_bank, early_cuts, image, states, report=not partitioned,
                    fourth_catalogues=fourth_catalogues, mixed_catalogues=mixed_catalogues,
                    nine_inclusions=nine_inclusions, nine_preimages=nine_preimages)
    if not partitioned:
        print(f'{count:,} fourth candidates and {len(fourths):,} projected survivors '
              f'in {monotonic() - start:.1f}s.', flush=True)
        after_views, counts = check(fourths)
        return count, len(fourths), after_views, counts

    context = fixed_tail_context(prefix, third, counter, choice_screen, templates, atlas, mergers, cut_bank,
                                 early_cuts, proof_sha256)
    prior_contexts = ()
    if fourth_catalogues is not None:
        from d17_catalogue_families import catalogue_tail_context

        prior_contexts = (context,)
        context = catalogue_tail_context(context)
        if preimage_count:
            from d17_catalogue_preimages import preimage_tail_context

            prior_contexts += (context,)
            context = preimage_tail_context(context)
        if mixed_catalogues is not None:
            from d17_mixed_catalogues import mixed_tail_context

            prior_contexts += (context,)
            context = mixed_tail_context(context, mixed_catalogues.binary)
        if initial_count:
            from d17_initial_catalogue_transfers import initial_tail_contexts

            earlier, current = initial_tail_contexts(context)
            prior_contexts += (context, earlier)
            context = current
    if nine_inclusions is not None:
        from nine_wire_catalogue_inclusions import nine_wire_inclusion_tail_context

        prior_contexts += (context,)
        context = nine_wire_inclusion_tail_context(context)
    if nine_family_count:
        from nine_wire_catalogue_families import nine_wire_family_tail_context

        prior_contexts += (context,)
        context = nine_wire_family_tail_context(context)
    if nine_transfer_count:
        from nine_wire_catalogue_transfers import nine_wire_transfer_tail_context

        prior_contexts += (context,)
        context = nine_wire_transfer_tail_context(context)
    directory = checkpoint_dir / 'fourth-tails'
    directory.mkdir(parents=True, exist_ok=True)
    work = [(index, batch) for index, batch in fourths if batch]
    if snapshot:
        work.sort(key=lambda part: len(part[1]))
    projected = after_views = reused = checked = 0
    totals = [0, 0, 0, 0]
    for index, num_fourths, size, counts, saved in replay_tail_partitions(
            directory, context, work, check, workers=checkpoint_workers, prior_contexts=prior_contexts):
        projected += num_fourths
        after_views += size
        totals = [old + new for old, new in zip(totals, counts, strict=True)]
        if saved:
            reused += 1
        else:
            checked += 1
            print(f'Closed fourth partition {index} with {num_fourths:,} projected fourths, '
                  f'{size:,} after cut-four views and {counts[0]:,} fifths.', flush=True)
    print(f'{count:,} fourth candidates in {len(fourths):,} completed partitions. '
          f'{projected:,} projected survivors, {after_views:,} after cut-four views. '
          f'Tails checked for {checked:,} partitions and reused for {reused:,}.', flush=True)
    return count, projected, after_views, tuple(totals)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    selection = parser.add_mutually_exclusive_group()
    selection.add_argument('--case', choices=tuple(BRANCHES), action='append')
    selection.add_argument('--r0047-size-five', action='store_true',
                           help='replay all size-five third representatives of n18-r0047')
    selection.add_argument('--size-five', choices=tuple(SIZE_FIVE_PROJECTED), action='append',
                           help='replay a reduced case with the compiled projected join')
    selection.add_argument('--rich-size-five', metavar='CASE', action='append',
                           help='replay a case with rich signed views at cut three, may be repeated')
    selection.add_argument('--rich-seven', choices=tuple(RICH_SEVEN_EXAMPLES),
                           help='replay seven-comparison examples with the richer signed slices')
    selection.add_argument('--fixed-third', type=Path, metavar='PREFIX', action='append',
                           help='exclude three fixed layers from JSON using the checked proof banks, may be repeated')
    selection.add_argument('--fixed-lemma', choices=tuple(FIXED_THIRD_LEMMAS), action='append',
                           help='replay a fixed three-layer exclusion, may be repeated')
    selection.add_argument('--r0381-fixed-transfer', action='store_true',
                           help='exclude two n18-r0381 thirds through one fixed n18-r0169 target')
    selection.add_argument('--r0116-family-third', action='store_true',
                           help='replay the six-comparison third with the two-view family obstruction')
    selection.add_argument('--r0002-mate-third', action='store_true',
                           help='replay the five-comparison third with the six-matching mate proof')
    selection.add_argument('--r0002-last-third', action='store_true',
                           help='replay the last five-comparison third of n18-r0002')
    selection.add_argument('--r0002-six-third', action='store_true',
                           help='replay a six-comparison third of n18-r0002')
    selection.add_argument('--r0002-dense-six-third', action='store_true',
                           help='replay the six-comparison third using the mixed ten-wire join')
    selection.add_argument('--r0040-six-pilots', action='store_true',
                           help='replay three six-comparison thirds of n18-r0040')
    selection.add_argument('--fourth-augmentation-census', action='store_true',
                           help='count fourths removed by conditional augmentation in three branches')
    selection.add_argument('--fourth-rewrite-census', action='store_true',
                           help='check four-wire rewrites in eight seven-comparison branches of n18-r0381')
    selection.add_argument('--r0381-dense-thirds', type=int, choices=(7, 8),
                           help='replay selected dense n18-r0381 thirds with cut-three symmetries')
    selection.add_argument('--r0381-fixed-views', action='store_true',
                           help='replay two n18-r0381 thirds using views fixed by a partial fourth matching')
    selection.add_argument('--r0381-fourth-transfers', action='store_true',
                           help='check individual fourth comparisons that transfer to an earlier start')
    selection.add_argument('--r0381-fourth-pairs', action='store_true',
                           help='exclude a size-nine third using paired fourth transfers')
    selection.add_argument('--r0381-expanded-fourth-pairs', action='store_true',
                           help='exclude a size-nine third using expanded paired fourth transfers')
    selection.add_argument('--r0381-fourth-rank', action='store_true',
                           help='exclude size-eight and size-nine thirds using signed views and the sixth rank test')
    selection.add_argument('--r0381-retained-third-rewrites', action='store_true',
                           help='count fourths removed by larger or earlier thirds that retain the fourth')
    selection.add_argument('--r0381-small-basis', action='store_true',
                           help='replay two seven-comparison n18-r0381 thirds using 33 or 34 signed views')
    selection.add_argument('--r0169-size-six', action='store_true',
                           help='replay the n18-r0169 six-comparison thirds in the ordered cover')
    selection.add_argument('--r0379-retained-additions', action='store_true',
                           help='check eight retained-fourth addition examples')
    selection.add_argument('--r0379-size-six', action='store_true',
                           help='replay all six-comparison thirds of n18-r0379')
    parser.add_argument('--path-shift', action='store_true',
                        help='apply four-wire path conflicts in the individual branch replay')
    parser.add_argument('--count-only', action='store_true',
                        help='stop after verifying the expanded fourth-pair census')
    parser.add_argument('--d17-cut-bank', action='store_true',
                        help='include D(17) cut-four and cut-five proofs when replaying named lemmas')
    parser.add_argument('--d17-early-cuts', action='store_true',
                        help='also use the cut-three D(17) requirements when replaying named lemmas')
    parser.add_argument('--fourth-checkpoints', type=Path, metavar='DIR',
                        help='save and reuse narrow replays, fourth-search partitions and their suffix proofs')
    parser.add_argument('--narrow-replay-cache', type=Path, metavar='DIR',
                        help='reuse completed narrow proof checks from this directory')
    parser.add_argument('--fourth-snapshot', action='store_true',
                        help='prove the tails of already saved fourth partitions while the native search runs')
    parser.add_argument('--jobs', type=int, default=4,
                        help='number of narrow replay and checkpointed fourth and suffix workers')
    args = parser.parse_args()
    if args.jobs < 1:
        parser.error('--jobs must be positive')
    if args.count_only and not args.r0381_expanded_fourth_pairs:
        parser.error('--count-only applies to --r0381-expanded-fourth-pairs')
    if (args.d17_cut_bank or args.d17_early_cuts) and not (
        args.fixed_third or args.fixed_lemma or args.r0381_fixed_transfer
    ):
        parser.error('--d17-cut-bank and --d17-early-cuts require a fixed-prefix replay')
    fixed_replay = args.fixed_third or args.fixed_lemma or args.r0381_fixed_transfer
    if args.fourth_checkpoints is not None and not (fixed_replay or args.rich_size_five):
        parser.error('--fourth-checkpoints requires a fixed-prefix or rich size-five replay')
    if args.fourth_snapshot and (args.fourth_checkpoints is None or not fixed_replay):
        parser.error('--fourth-snapshot requires a fixed-prefix replay with --fourth-checkpoints')
    restricted = (args.size_five, args.rich_size_five, args.rich_seven, args.fixed_third, args.fixed_lemma,
                  args.r0381_fixed_transfer, args.r0047_size_five,
                  args.r0116_family_third, args.r0002_mate_third, args.r0002_last_third,
                  args.r0002_six_third, args.r0002_dense_six_third, args.r0040_six_pilots,
                  args.fourth_augmentation_census,
                  args.fourth_rewrite_census, args.r0381_dense_thirds, args.r0381_fixed_views,
                  args.r0381_fourth_transfers, args.r0381_fourth_pairs, args.r0381_expanded_fourth_pairs,
                  args.r0381_fourth_rank,
                  args.r0381_small_basis, args.r0381_retained_third_rewrites,
                  args.r0169_size_six, args.r0379_retained_additions, args.r0379_size_six)
    if args.path_shift and any(restricted):
        parser.error('--path-shift applies to --case replays')
    raw_requests = {}
    for path in dict.fromkeys(args.fixed_third or ()):
        try:
            prefix, third = read_fixed_third(path)
        except (OSError, ValueError) as error:
            parser.error(str(error))
        raw_requests.setdefault((*prefix, third), []).append(path)
    certificate = CERTIFICATE.read_bytes()
    proof = json.loads(gzip.decompress(certificate))
    proof_sha256 = sha256(certificate).hexdigest()
    cover = COVER.read_bytes()
    if sha256(cover).hexdigest() != proof['cover_sha256']:
        raise ValueError('The two-layer cover changed')
    prefixes = {row['case_id']: row['layers'] for row in map(json.loads, cover.splitlines())}
    receipt_directory = None
    if args.fourth_checkpoints is not None and fixed_replay and not args.fourth_snapshot:
        receipt_directory = fixed_third_receipt_directory(args.fourth_checkpoints, proof_sha256)
    fixed_requests = []
    if raw_requests:
        from r0381_obligation_cover import (
            find_equivalent, fixed_augmentation_matches, fixed_lemma_buckets, fixed_lemma_prefixes, fixed_matches,
            image_keys, layers_key, third_image,
        )

        named = fixed_lemma_prefixes({case: layers_key(prefix) for case, prefix in prefixes.items()})
        saved_keys, saved = ({}, {}) if receipt_directory is None else load_fixed_third_receipts(receipt_directory)
        known = named | saved
        proved = r0381_fixed_transfer(prefixes, requested=raw_requests)
        keys = image_keys(raw_requests.keys() - known.keys() - proved.keys())
        if keys:
            buckets = fixed_lemma_buckets(image_keys(named.keys() - saved.keys()) | saved_keys)
            proved.update((layers, match['lemma'])
                          for layers, match in fixed_matches(keys, known, buckets=buckets).items())
        remaining = {}
        for layers in keys.keys() - proved.keys():
            if 0 in single_sentinel_scopes(layers):
                proved[layers] = 'the single-sentinel descent to D(17)'
            else:
                remaining[layers] = keys[layers]
        if remaining:
            proved.update(fixed_augmentation_matches(remaining, known, buckets=buckets))
        groups = {}
        for layers, paths in raw_requests.items():
            name = known.get(layers) or proved.get(layers)
            if name is not None:
                for path in paths:
                    print(f'All completions of {path} are excluded by {name}.', flush=True)
                continue
            group = groups.setdefault(keys[layers], {})
            equivalent = find_equivalent(third_image(layers), group) if group else None
            representative = layers if equivalent is None else equivalent[0]
            group.setdefault(representative, []).extend(paths)
        fixed_requests.extend((tuple(paths), layers[:2], layers[2], None)
                              for group in groups.values() for layers, paths in group.items())
        if not fixed_requests:
            return
    fixed_names = ('n18-r0169-shared-transfer',) if args.r0381_fixed_transfer else args.fixed_lemma or ()
    for name in dict.fromkeys(fixed_names):
        case, third, expected = FIXED_THIRD_LEMMAS[name]
        fixed_requests.append(((name,), prefixes[case], third, expected))
    if args.r0381_fixed_transfer:
        r0381_fixed_transfer(prefixes)
    rich_cases = dict.fromkeys(args.rich_size_five or ())
    if unknown := rich_cases.keys() - prefixes.keys():
        parser.error(f'unknown two-layer case: {", ".join(sorted(unknown))}')
    with TemporaryDirectory(prefix='d18-signed-branch-') as temporary:
        directory = Path(temporary)
        if rich_cases:
            size_five_screen = compile_size_five_screen(directory)
            for case in list(rich_cases):
                thirds = rich_size_five_thirds(case, prefixes[case], screen=size_five_screen)
                if thirds:
                    rich_cases[case] = thirds
                else:
                    print(f'{case}. The size-five third representatives are excluded.', flush=True)
                    del rich_cases[case]
            if not rich_cases:
                return
        replay_cache = args.narrow_replay_cache
        if replay_cache is None and args.fourth_checkpoints is not None:
            replay_cache = args.fourth_checkpoints / 'narrow-replays'
        token = compile_token(directory, replay_cache=replay_cache)
        binaries = [compile_fiber_counter(directory, name='nine_real_fibers'),
                    directory / 'signed_mate_screen', directory / 'matching_atlas_screen']
        for path in binaries[1:]:
            subprocess.run(['c++', '-O3', '-std=c++17', str(HERE / f'{path.name}.cpp'),
                            '-o', str(path)], check=True)
        if args.fourth_augmentation_census:
            verify_fourth_augmentation_census(prefixes, *binaries[:2])
            return
        if args.fourth_rewrite_census:
            verify_fourth_rewrite_census(prefixes['n18-r0381'], *binaries[:2], args.jobs)
            return
        if args.r0379_retained_additions:
            verify_r0379_retained_additions(prefixes['n18-r0379'], *binaries[:2])
            return
        if args.r0381_retained_third_rewrites:
            verify_r0381_retained_third_rewrites(prefixes['n18-r0381'], *binaries[:2])
            return
        if args.r0381_expanded_fourth_pairs:
            expanded = verify_r0381_expanded_fourth_pairs(prefixes['n18-r0381'], *binaries[:2])
            if args.count_only:
                return
        templates, atlas = replay_catalogues(token, proof['templates'], 2, args.jobs)
        header = projection_input(templates, atlas, require_complete=True)
        print(f'{len(atlas)} two-layer catalogues replayed.', flush=True)
        if args.r0169_size_six:
            replay_r0169_size_six(prefixes['n18-r0169'], *binaries[:2], header, args.jobs)
            return
        if args.r0381_small_basis:
            replay_r0381_small_basis(prefixes['n18-r0381'], *binaries[:2], header)
            return
        if args.rich_seven:
            case = args.rich_seven
            replay_rich_seven(case, prefixes[case], *binaries, header, templates, atlas,
                              token, proof, args.jobs)
            return
        if args.size_five:
            for case in args.size_five:
                replay_projected_size_five(case, prefixes[case], *binaries[:2], header, args.jobs)
            return
        if args.r0047_size_five:
            prefix = prefixes[SIZE_FIVE_CASE]
            residual = size_five_replay(prefix, *binaries, header, templates, atlas, args.jobs)
            mergers = {k: merge_catalogue(token, k, args.jobs)[:2] for k in (3, 4)}
            records = [proof['sixth_templates'][ref] for ref in SIZE_FIVE_SIXTH_REFS]
            sixth_templates, sixth_atlas = replay_catalogues(token, records, 3, args.jobs)
            replay_sixths(prefix, residual, binaries[0], binaries[2], templates, atlas, mergers,
                          sixth_templates, sixth_atlas)
            return
        mergers = {k: merge_catalogue(token, k, args.jobs)[:2] for k in (3, 4)}
        check_cycle(token)
        print(f'{len(atlas)} two-layer and {len(mergers)} sorted-pair catalogues replayed.', flush=True)
        if fixed_requests:
            use_early_cuts = bool(args.fixed_third or args.d17_early_cuts)
            use_d17_bank = use_early_cuts or args.d17_cut_bank
            cut_bank = None
            if use_d17_bank or EARLY_FIXED_LEMMAS.intersection(fixed_names):
                from d17_cut_four import D17CutBank

                cut_bank = D17CutBank(directory)

            @cache
            def sixth_catalogues():
                singleton = sum(edge_bits(9)[edge] for edge in SINGLETON_MATCHING)
                records = [*proof['sixth_templates'], (SINGLETON_PREFIX, [singleton])]
                return replay_catalogues(token, records, 3, args.jobs)

            @cache
            def family_screen():
                # Preserve the ordinary executable's identity for existing native journals.
                binary = directory / 'signed_mate_screen_families'
                subprocess.run(['c++', '-O3', '-std=c++17', '-DCHECK_FOURTH_FAMILIES',
                                str(HERE / 'signed_mate_screen.cpp'), '-o', str(binary)], check=True)
                return binary

            for names, prefix, third, expected in fixed_requests:
                name = names[0]
                print(f'Checking {", ".join(map(str, names))}.', flush=True)
                required_early = name in EARLY_FIXED_LEMMAS
                bank = cut_bank if use_d17_bank or required_early else None
                counts = replay_fixed_third(prefix, third, *binaries, header, templates, atlas, mergers,
                                            sixth_catalogues, cut_bank=bank,
                                            early_cuts=use_early_cuts or required_early,
                                            checkpoint_dir=args.fourth_checkpoints, checkpoint_workers=args.jobs,
                                            proof_sha256=proof_sha256, snapshot=args.fourth_snapshot,
                                            family_screen=family_screen if expected is None else None,
                                            mixed_catalogue_directory=directory if expected is None else None)
                if args.fourth_snapshot:
                    continue
                if expected is not None:
                    if args.d17_early_cuts and not required_early:
                        if any(actual > limit for actual, limit in zip(counts[:3], expected[:3], strict=True)):
                            raise ValueError(f'The D(17) scopes increased the census for {name}')
                    elif counts[:3] != expected[:3] or (bank is None and counts[3] != expected[3]):
                        raise ValueError(f'The fixed lemma census changed for {name}')
                if receipt_directory is not None:
                    from r0381_obligation_cover import layers_key

                    save_fixed_third_receipt(receipt_directory, layers_key((*prefix, third)))
                for label in ('both n18-r0381 thirds',) if args.r0381_fixed_transfer else names:
                    print(f'All completions of {label} are excluded.', flush=True)
            return
        if args.r0381_fourth_transfers:
            replay_r0381_fourth_transfers(prefixes['n18-r0381'], *binaries, header, templates, atlas, mergers,
                                         token, proof, args.jobs)
            return
        if args.r0381_fourth_pairs:
            replay_r0381_fourth_pairs(prefixes['n18-r0381'], *binaries, header, templates, atlas, mergers,
                                      token, proof, args.jobs)
            return
        if args.r0381_expanded_fourth_pairs:
            replay_r0381_expanded_fourth_suffix(prefixes['n18-r0381'], *binaries, header, templates, atlas,
                                                mergers, token, proof, args.jobs, expanded)
            return
        if args.r0381_fourth_rank:
            replay_r0381_fourth_rank(prefixes['n18-r0381'], *binaries, header, templates, atlas,
                                    mergers, token, proof, args.jobs)
            return
        if args.r0381_dense_thirds or args.r0381_fixed_views:
            prefix = prefixes['n18-r0381']
            residual = replay_r0381_dense_thirds(args.r0381_dense_thirds, prefix, *binaries, header,
                                                 templates, atlas, mergers, args.jobs,
                                                 fixed_views=args.r0381_fixed_views)
            if residual:
                records = [proof['sixth_templates'][ref] for ref in R0381_DENSE_SIXTH_REFS]
                sixth_templates, sixth_atlas = replay_catalogues(token, records, 3, args.jobs)
                replay_sixths(prefix, residual, binaries[0], binaries[2], templates, atlas, mergers,
                              sixth_templates, sixth_atlas, rich_slices=True, expected=(101, 101, 0),
                              pairwise_mates=True)
            return
        if args.r0002_last_third:
            replay_r0002_last_third(prefixes['n18-r0002'], *binaries, header, templates, atlas,
                                    mergers, token, proof, args.jobs)
            return
        if args.r0002_six_third:
            replay_r0002_six_third(prefixes['n18-r0002'], *binaries, header, templates, atlas, mergers)
            return
        if args.r0002_dense_six_third:
            replay_r0002_dense_six_third(prefixes['n18-r0002'], *binaries, header, templates, atlas,
                                         mergers, token, proof, args.jobs)
            return
        if args.r0040_six_pilots:
            replay_r0040_six_pilots(prefixes['n18-r0040'], *binaries, header, templates, atlas,
                                    mergers, token, proof, args.jobs)
            return
        if args.r0379_size_six:
            replay_r0379_size_six(prefixes['n18-r0379'], *binaries, header, templates, atlas, mergers,
                                  token, proof, args.jobs)
            return
        if args.rich_size_five:
            replay_rich_size_five_cases(rich_cases, prefixes, *binaries, header, templates, atlas, mergers,
                                        token, proof, directory, args.jobs, args.fourth_checkpoints)
            return
        if args.r0002_mate_third:
            from n0002_signed_mates import read_record, read_sixths

            record = read_record()
            replay_mate_third(prefixes[record['case']], record, *binaries, templates, atlas,
                              mergers, header, *read_sixths(token, proof, args.jobs))
            return
        if args.r0116_family_third:
            from n0116_signed_family import CASE, verify

            prefix = prefixes[CASE]
            replay_family_third(prefix, *binaries, templates, atlas, mergers, header)
            verify(prefix, proof, token, args.jobs)
            return
        for case in args.case or BRANCHES:
            replay(case, prefixes[case], *binaries, templates, atlas, mergers, header,
                   path_shift=args.path_shift)


if __name__ == '__main__':
    main()
