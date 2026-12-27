"""On-screen text for the New Year fireworks film.

LANG = 'en' -> the English film, 'ar' -> the Arabic film (MSA only).
The picture, the music and the timing are identical; only these strings change.
"""

LANG = 'ar'
RTL = LANG == 'ar'

# ---------------------------------------------------------------- Arabic (\u0641\u0635\u062d\u0649)
AR_QUESTION = ['\u0643\u064a\u0641 \u062a\u0646\u0641\u062c\u0631 \u0627\u0644\u0623\u0644\u0639\u0627\u0628 \u0627\u0644\u0646\u0627\u0631\u064a\u0629\u061f']

# (line 1, line 2, gold words as {(line, word_index)})
AR_CAPS = [
    ('\u0627\u0646\u0641\u062c\u0627\u0631 \u0627\u0644\u0628\u0627\u0631\u0648\u062f \u0627\u0644\u0623\u0633\u0648\u062f', '\u064a\u0642\u0630\u0641\u0647\u0627 \u0625\u0644\u0649 \u0627\u0644\u0623\u0639\u0644\u0649', {(0, 1), (0, 2)}),
    ('\u0627\u0644\u0627\u0646\u0641\u062c\u0627\u0631 \u0646\u0641\u0633\u0647 \u064a\u0634\u0639\u0644', '\u0641\u062a\u064a\u0644\u0627 \u0641\u064a \u0627\u0644\u062f\u0627\u062e\u0644', {(1, 0)}),
    ('\u0627\u0644\u0642\u0630\u064a\u0641\u0629 \u0645\u062d\u0634\u0648\u0629', '\u0628\u0627\u0644\u0646\u062c\u0648\u0645', {(1, 0)}),
    ('\u0627\u0644\u0646\u062c\u0648\u0645 \u062a\u0646\u0637\u0644\u0642', '\u0641\u064a \u0643\u0644 \u0627\u062a\u062c\u0627\u0647', {(1, 1)}),
    ('\u0643\u0644 \u0644\u0648\u0646 \u0647\u0648', '\u0645\u0639\u062f\u0646 \u064a\u062d\u062a\u0631\u0642', {(1, 1)}),
    ('\u0627\u0644\u0623\u0632\u0631\u0642 \u064a\u0646\u0635\u0647\u0631 \u0641\u0648\u0642', '1200 \u0645\u0626\u0648\u064a\u0629', {(0, 0)}),
    ('\u0627\u0644\u0646\u062c\u0648\u0645 \u0627\u0644\u0628\u0637\u064a\u0626\u0629 \u062a\u062a\u062f\u0644\u0649', '\u0643\u0627\u0644\u0623\u063a\u0635\u0627\u0646', {(1, 0)}),
    ('\u0642\u0630\u064a\u0641\u0629 \u0648\u0627\u062d\u062f\u0629 \u062a\u062d\u0645\u0644', '\u0639\u062f\u0629 \u0627\u0646\u0641\u062c\u0627\u0631\u0627\u062a', {(1, 0)}),
    ('\u0627\u0644\u062f\u0648\u064a \u0647\u0648', '\u0627\u062e\u062a\u0631\u0627\u0642 \u062d\u0627\u062c\u0632 \u0627\u0644\u0635\u0648\u062a', {(1, 0)}),
    ('\u0643\u0644\u0645\u0627 \u0643\u0628\u0631\u062a \u0627\u0644\u0642\u0630\u064a\u0641\u0629', '\u0627\u0631\u062a\u0641\u0639 \u0627\u0646\u0641\u062c\u0627\u0631\u0647\u0627', {(1, 1)}),
]

AR_FINALE_CAP = ('\u0643\u0644 \u0639\u0627\u0645', '\u0648\u0623\u0646\u062a\u0645 \u0628\u062e\u064a\u0631', {(1, 1)})
AR_MID = ('\u0633\u0646\u0629 \u0633\u0639\u064a\u062f\u0629', {(0, 0), (0, 1)})
AR_FINALE_TEXT = ['\u0633\u0646\u0629 \u0633\u0639\u064a\u062f\u0629']

# ---------------------------------------------------------------- English
EN_QUESTION = ['HOW DOES A FIREWORK', 'KNOW WHEN TO BURST?']
EN_FINALE_TEXT = ['HAPPY', 'NEW YEAR']

if RTL:
    QUESTION = AR_QUESTION
    CAPS = AR_CAPS
    FINALE_CAP = AR_FINALE_CAP
    MID_LINES = [AR_MID[0]]
    MID_GOLD = AR_MID[1]
    FINALE_TEXT = AR_FINALE_TEXT
else:
    QUESTION = EN_QUESTION
    CAPS = None          # film.py keeps its own English captions
    FINALE_CAP = None
    MID_LINES = ['HAPPY NEW YEAR']
    MID_GOLD = {(0, 0), (0, 2)}
    FINALE_TEXT = EN_FINALE_TEXT
