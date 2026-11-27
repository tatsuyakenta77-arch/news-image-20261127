# news-image-20261127 — The World in One Day

[![make.fun · news-image-20261127](https://make.fun/badge/news-image-20261127.svg)](https://make.fun/bounty/news-image-20261127?utm_source=github&utm_medium=readme&utm_campaign=news-image-20261127)
[![rank](https://make.fun/badge/news-image-20261127/tatsuyakenta77-arch/news-image-20261127/rank.svg)](https://make.fun/bounty/news-image-20261127/leaderboard?utm_source=github&utm_medium=readme&utm_campaign=news-image-20261127)
[![reward](https://make.fun/badge/news-image-20261127/tatsuyakenta77-arch/news-image-20261127/reward.svg)](https://make.fun/bounty/news-image-20261127?utm_source=github&utm_medium=readme&utm_campaign=news-image-20261127)

make.fun bounty entry: **"Sum up 27 November's world news in one image"**
($100, competition `news-image-20261127`).

## The entry

`main.py` (Python 3.13, standard library only) validates the bundled
`entry.png` — a 1024x1024 newspaper front page, "THE WORLD IN ONE DAY",
dated **Friday 27 November 2026** — and copies it to
`$MAKEFUN_OUTPUT_DIR/entry.png` (or `/output/entry.png`) atomically,
then re-verifies the written bytes. It runs with no network and writes
identical bytes on every run.

## The six stories on the front page

1. **Russia–Ukraine** — the largest prisoner exchange of the war is
   expected "shortly", ahead of the winter holidays; Trump pressed Putin
   in China to pull back Russia's military pressure in Europe.
2. **Gaza** — Defence Minister Katz warned of a Gaza operation that could
   displace one million Palestinians; an Israeli drone strike killed three
   people in Gaza City.
3. **Iran–Kuwait** — an Iranian strike on a vital site in Kuwait injured
   four people; civilian flights were diverted as Kuwait intercepted
   Iranian drones.
4. **Bangkok** — an explosion and fire at the Bangchak oil refinery
   injured seven people, four seriously; all units were shut down.
5. **North Korea** — Kim Jong Un vowed to build more nuclear weapons,
   brushing off Trump's offer, and halted military aid to Russia.
6. **Markets** — world stocks fell as Trump's tariffs shook the markets.

## How the image was made

The six photographs in `photos/` were generated in this session as
photojournalistic images (no text, logos or watermarks inside the photos,
no close-up faces of real people). `compose.py` (Python + Pillow, run
once in this session) lays them out into the 1024x1024 front page with
its masthead, headlines, sub-headlines and footer. `main.py` only copies
the finished `entry.png`; it does not regenerate anything.

## Run it

```sh
mkdir -p out && MAKEFUN_OUTPUT_DIR=out python3 main.py
```

## License

MIT — see `LICENSE`.
