# World public holidays

`holidays.json` lists the public holidays of about 246 countries and regions, from last year to four years ahead.
It is generated every month from the open-source [holidays](https://github.com/vacanza/holidays) library (MIT License).

- `names`: `[English, Chinese]`; Chinese is empty when there is no translation.
- `countries`: country code → year → list of `[MMDD, index in names]`; a third value `1` marks a make-up working day.
- Islamic holidays are often estimates and can differ by a day. No guarantee of accuracy.

Update by hand: `pip install holidays && python generate.py`
