# Margaret: my design note

## What I built

A Streamlit app where a student talks to Margaret by voice. Each turn, Gemini listens to the recording and returns what was said, how the student treated her, whether the student seems upset, and her reply. Edge TTS reads the reply aloud.

## Why this way

I keep a trust score from 0 to 10 in my code so being rushed or forceful has a clear and lasting effect. The trainer message is fixed text so it stays the same from one run to the next. Feedback checks consent and dignity rather than whether Margaret showered.

## Limitations

You record and then wait, so it is not a live conversation. The model can misjudge tone or distress, so a trainer should be nearby. The voice only roughly suits an 82-year-old. On the free tier, Google may use inputs to improve its products.

## Cost per session

Free on the free tier. On the paid tier I estimate US$0.01-0.02 for 10 turns (hosting not included).

## Next

Test with more voices and accents, ask care trainers to review Margaret and the feedback, make replies faster, and add more scenarios.
