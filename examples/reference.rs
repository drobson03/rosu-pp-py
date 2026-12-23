//! Prints the results of calling rosu-pp directly, without any bindings, for a
//! range of maps, mods, and scores.
//!
//! `tests/test_reference.py` replays each case in Python and compares every
//! field. Regenerate the results whenever the rosu-pp dependency changes:
//!
//! ```sh
//! cargo run --example reference --features reference > tests/fixtures/reference.txt
//! ```

use rosu_pp::{
    any::hitresult_generator::{Closest, Fast},
    model::mode::GameMode,
    Beatmap, Difficulty, GradualDifficulty, GradualPerformance, Performance,
};

/// Map id, target mode, combo of a score that's not a full combo
const MAPS: [(u32, GameMode, u32); 7] = [
    (2785319, GameMode::Osu, 500),
    (1028484, GameMode::Taiko, 150),
    (2118524, GameMode::Catch, 400),
    (1638954, GameMode::Mania, 400),
    (2785319, GameMode::Taiko, 500),
    (2785319, GameMode::Catch, 500),
    (2785319, GameMode::Mania, 500),
];

/// NM, HDHR, DTFL, EZHT
const MODS: [u32; 4] = [0, 8 + 16, 64 + 1024, 2 + 256];

const PASSED_OBJECTS: u32 = 100;

fn main() {
    for (id, mode, combo) in MAPS {
        let path = format!("{}/tests/fixtures/{id}.osu", env!("CARGO_MANIFEST_DIR"));
        let original = Beatmap::from_path(path).unwrap();

        for mods in MODS {
            let map = original.clone().convert(mode, &mods.into()).unwrap();
            let case = format!("map={id} mode={} mods={mods}", mode as u8);

            for lazer in [true, false] {
                let difficulty = Difficulty::new().mods(mods).lazer(lazer);
                let case = format!("{case} lazer={}", u8::from(lazer));

                let attrs = difficulty.calculate(&map);
                println!("difficulty {case}\t{attrs:?}");

                let attrs = Performance::new(&map).difficulty(difficulty.clone());
                println!("performance {case}\t{:?}", attrs.calculate());

                let mut perf = Performance::new(&map)
                    .difficulty(difficulty.clone())
                    .accuracy(97.0)
                    .combo(combo)
                    .misses(3);

                let mut score = format!("accuracy=97 combo={combo} misses=3");

                if mode == GameMode::Osu && !lazer {
                    perf = perf.legacy_total_score(2_000_000);
                    score.push_str(" legacy_total_score=2000000");
                }

                let state = perf.generate_state();
                println!("state {case} {score}\t{state:?}");
                println!("performance {case} {score}\t{:?}", perf.calculate());

                if mods == 0 {
                    let perf = Performance::new(&map)
                        .difficulty(difficulty.clone())
                        .accuracy(90.0)
                        .misses(3);

                    let fast = perf.clone().hitresult_generator::<Fast>().generate_state();
                    println!("state {case} accuracy=90 misses=3 generator=0\t{fast:?}");

                    let closest = perf.hitresult_generator::<Closest>().generate_state();
                    println!("state {case} accuracy=90 misses=3 generator=1\t{closest:?}");
                }

                let n = PASSED_OBJECTS as usize - 1;

                let attrs = GradualDifficulty::new(difficulty.clone(), &map).nth(n);
                println!("gradual_difficulty {case} n={n}\t{:?}", attrs.unwrap());

                let state = Performance::new(&map)
                    .difficulty(difficulty.clone())
                    .passed_objects(PASSED_OBJECTS)
                    .accuracy(97.0)
                    .misses(3)
                    .generate_state();
                let attrs = GradualPerformance::new(difficulty, &map).nth(state, n);
                println!("gradual_performance {case} n={n}\t{:?}", attrs.unwrap());
            }

            // The lists are long so limit them to DTFL and maps that aren't converted
            if mods == 64 + 1024 && !map.is_convert {
                let strains = Difficulty::new().mods(mods).strains(&map);
                println!("strains {case}\t{strains:?}");
            }
        }
    }
}
