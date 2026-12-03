# Data folder

One folder per product, named with a short slug (e.g. `asus_g14`):

```
data/
  asus_g14/
    specs.txt     # official spec sheet + marketing copy, blank line between sections
    reviews.txt   # buyer reviews separated by a line of ---
```

The raw files are not committed (they are third-party content). To run the project,
create them yourself following the formats below, then run `python ingest.py`.

## specs.txt
```
Battery
76WHrs, 4S1P, 4-cell Li-ion

Weight
1.70 Kg (3.75 lbs)

The Zephyrus G14 changes the game for portability by packing ... weighing just 1.6kg.
```

## reviews.txt
```
Rating: 4
Incentivized: no
Review text...
---
Rating: 2
Review text...
---
```
`Rating` (1–5) and `Incentivized` (yes/no) lines are optional.
