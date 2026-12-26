import pytest

import rosu_pp_py as rosu
from rosu_pp_py import ArgsError

from .conftest import FIXTURES


class TestPerformanceCreation:
    def test_default(self):
        perf = rosu.Performance()
        assert perf is not None

    def test_with_mods(self):
        perf = rosu.Performance(mods=8 + 64)
        assert perf is not None

    def test_with_accuracy(self):
        perf = rosu.Performance(accuracy=99.5)
        assert perf is not None

    def test_with_combo(self):
        perf = rosu.Performance(combo=500)
        assert perf is not None

    def test_with_misses(self):
        perf = rosu.Performance(misses=1)
        assert perf is not None

    def test_with_hitresult_priority(self):
        perf = rosu.Performance(hitresult_priority=rosu.HitResultPriority.BestCase)
        assert perf is not None

    def test_with_hitresult_generator(self):
        perf = rosu.Performance()
        perf.set_hitresult_generator(rosu.HitResultGenerator.Fast, rosu.GameMode.Osu)


class TestPerformanceSetters:
    def test_set_mods(self, perf):
        perf.set_mods(8 + 64)

    def test_set_clock_rate(self, perf):
        perf.set_clock_rate(1.5)

    def test_set_ar(self, perf):
        perf.set_ar(10.0, True)

    def test_set_cs(self, perf):
        perf.set_cs(4.0, False)

    def test_set_hp(self, perf):
        perf.set_hp(5.0, True)

    def test_set_od(self, perf):
        perf.set_od(8.0, False)

    def test_set_accuracy(self, perf):
        perf.set_accuracy(99.0)

    def test_set_combo(self, perf):
        perf.set_combo(500)

    def test_set_misses(self, perf):
        perf.set_misses(2)

    def test_set_n300(self, perf):
        perf.set_n300(100)

    def test_set_n100(self, perf):
        perf.set_n100(50)

    def test_set_n50(self, perf):
        perf.set_n50(10)

    def test_set_n_geki(self, perf):
        perf.set_n_geki(50)

    def test_set_n_katu(self, perf):
        perf.set_n_katu(30)

    def test_set_large_tick_hits(self, perf):
        perf.set_large_tick_hits(20)

    def test_set_small_tick_hits(self, perf):
        perf.set_small_tick_hits(10)

    def test_set_slider_end_hits(self, perf):
        perf.set_slider_end_hits(5)

    def test_set_legacy_total_score(self, perf):
        perf.set_legacy_total_score(1000000)

    def test_set_hitresult_priority(self, perf):
        perf.set_hitresult_priority(rosu.HitResultPriority.WorstCase)

    def test_set_hitresult_generator(self, perf):
        perf.set_hitresult_generator(rosu.HitResultGenerator.Closest, rosu.GameMode.Osu)

    def test_set_hitresult_generator_all_modes(self, perf):
        perf.set_hitresult_generator(rosu.HitResultGenerator.Fast, None)


class TestPerformanceCalculate:
    def test_calculate_with_beatmap(self, perf, osu_map):
        attrs = perf.calculate(osu_map)
        assert attrs is not None
        assert attrs.pp >= 0
        assert attrs.difficulty is not None

    def test_calculate_with_difficulty_attrs(self, diff, perf, osu_map):
        diff_attrs = diff.calculate(osu_map)
        perf.set_accuracy(99.0)
        attrs = perf.calculate(diff_attrs)
        assert attrs is not None
        assert attrs.pp >= 0

    def test_calculate_with_performance_attrs(self, perf, osu_map):
        attrs1 = perf.calculate(osu_map)
        perf.set_accuracy(100)
        attrs2 = perf.calculate(attrs1)
        assert attrs2 is not None
        assert attrs2.pp >= 0

    def test_state(self, perf, osu_map):
        perf.set_accuracy(95.0)
        perf.set_misses(2)
        expected = perf.calculate(osu_map)
        state = expected.state

        assert rosu.Performance(state=state).calculate(osu_map).pp == expected.pp

        perf = rosu.Performance()
        perf.set_state(state)
        assert perf.calculate(osu_map).pp == expected.pp

        # Individual values take precedence
        perf.set_misses(5)
        attrs = perf.calculate(osu_map)
        assert attrs.state.misses == 5
        assert attrs.pp < expected.pp

        perf = rosu.Performance(state=state)
        perf.set_state(None)
        assert perf.calculate(osu_map).pp == rosu.Performance().calculate(osu_map).pp

    def test_invalid_state_raises(self):
        with pytest.raises(TypeError):
            rosu.Performance(state=123)

    def test_hitresult_generator_kwarg(self, perf):
        map = rosu.Beatmap(path=str(FIXTURES / "1638954.osu"))
        closest = rosu.HitResultGenerator.Closest

        perf.set_accuracy(75.6)
        fast_state = repr(perf.calculate(map).state)
        perf.set_hitresult_generator(closest)
        closest_state = repr(perf.calculate(map).state)
        assert closest_state != fast_state

        perf = rosu.Performance(accuracy=75.6, hitresult_generator=closest)
        assert repr(perf.calculate(map).state) == closest_state

    @pytest.mark.parametrize(
        ("id", "generator"),
        [
            (2785319, rosu.HitResultGenerator.Fast),
            (1028484, rosu.HitResultGenerator.Closest),
            (2118524, rosu.HitResultGenerator.Fast),
            (1638954, rosu.HitResultGenerator.Fast),
        ],
    )
    def test_default_hitresult_generator(self, perf, id, generator):
        map = rosu.Beatmap(path=str(FIXTURES / f"{id}.osu"))

        perf.set_accuracy(83.3)
        perf.set_misses(3)
        default = repr(perf.calculate(map).state)
        perf.set_hitresult_generator(generator, map.mode)
        assert repr(perf.calculate(map).state) == default

    def test_calculate_invalid_arg_raises(self, perf):
        with pytest.raises(ArgsError):
            perf.calculate("invalid")

    def test_difficulty_builder(self, perf):
        diff = perf.difficulty()
        assert diff is not None


class TestPerformanceLegacyTotalScore:
    # Output of osu-tools (d75057ee4e) with osu! 6d791db986:
    # simulate osu 2785319.osu -m CL --goods 21 --mehs 3 --combo 300
    # --legacy-total-score <score>
    @pytest.mark.parametrize(
        ("score", "pp", "effective_miss_count", "score_based_miss_count"),
        [
            (None, 159.80177303278924, 2.919, None),
            (0, 159.80177303278924, 2.919, None),
            (1, 110.62516809287807, 14.557447665165437, 14.557447665165437),
            (3456789, 149.36303218960953, 4.0159843131098425, 4.0159843131098425),
        ],
    )
    def test_matches_osu_tools(
        self, score, pp, effective_miss_count, score_based_miss_count
    ):
        map = rosu.Beatmap(path="tests/fixtures/2785319.osu")
        kwargs = {"n300": 577, "n100": 21, "n50": 3, "misses": 0, "combo": 300}
        perf = rosu.Performance(lazer=False, legacy_total_score=score, **kwargs)
        attrs = perf.calculate(map)

        assert attrs.pp == pytest.approx(pp, rel=1e-9)
        assert attrs.effective_miss_count == pytest.approx(
            effective_miss_count, rel=1e-9
        )

        if score_based_miss_count is None:
            assert attrs.score_based_estimated_miss_count is None
        else:
            assert attrs.score_based_estimated_miss_count == pytest.approx(
                score_based_miss_count, rel=1e-9
            )
