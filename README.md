# Front Page: Sunday 29 November 2026

[![make.fun](https://make.fun/badge/news-image-20261129.svg)](https://make.fun/c/news-image-20261129)
[![Rank](https://make.fun/badge/news-image-20261129/Naiononr/news-image-20261129/rank.svg)](https://make.fun/c/news-image-20261129)
[![Reward](https://make.fun/badge/news-image-20261129/Naiononr/news-image-20261129/reward.svg)](https://make.fun/c/news-image-20261129)

A program that draws one newspaper front page summing up the world news of
Sunday 29 November 2026, written with the Python standard library only.

## The page

**Lead — Spain votes today.** A snap general election: 38.7 million voters
choose all 350 Congress seats, 176 for a majority, polls 09:00–20:00 CET,
with the conservative People's Party leading the polls.

**Taiwan.** The opposition KMT wins 11 of 22 local posts to the DPP's 10;
the nuclear referendum passes with 62% voting yes (7,434,677 to 4,557,768).

**Strait of Hormuz.** Two more tankers explode and catch fire after hitting
mines near Khasab port, Iran's IRGC Navy says.

**Afghanistan.** A blast at a mining-explosives depot beside a school in
Asadabad, Kunar, kills 10 and wounds 110, most of them children.

**Gaza.** Funerals in Gaza City for two MSF watchmen killed outside an MSF
clinic; MSF staff killed in Gaza now number 17.

**Ukraine.** Zelensky says the sea-drone strike that sank the Russian
corvette Merkury was not cleared with European allies; Russian drone attacks
kill 10 civilians.

**Davis Cup.** Spain beat Great Britain 2–0 in Bologna and reach the final:
Jodar beat Norrie 6–2, 7–5; Alcaraz beat Fery 6–2, 6–1.

**Also today:** a 5.0 quake shakes Los Angeles; hackers breach the US Air
Force's Cloud One platform; Myanmar airstrikes kill about 60; Gukesh and
Sindarov draw 2–2 in the World Chess Championship; New Zealand's election
ends in deadlock; Macy's 100th parade steps off after its first-ever storm
delay; a US East Coast storm leaves 160,000 without power.

## Run it

```sh
mkdir -p out && MAKEFUN_OUTPUT_DIR=out python3 main.py
```

Writes `out/entry.png`: a 1024×1024 PNG, deterministic — two runs write
the same bytes. No network, no clock, no randomness.

## How it is drawn

`main.py` is a small pure-stdlib renderer: a raster canvas (rectangles,
lines, circles, polygon fills), a hand-built stroke font for the newspaper
capitals, and a PNG writer on top of `zlib` and `struct`. Every story,
headline and icon is drawn from code; nothing is copied in.
