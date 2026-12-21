# How do you find what works without copying it?

Compare each video with its own channel, not with the biggest channel you know. A million views is an ordinary day for some channels and a miracle for others. The score is `views / median views of that channel's other videos in the same format`, and it finds the miracles.

```
python harness/mining/outliers.py direction/channels.txt --top 20
```

You need a YouTube Data API key in the `YOUTUBE_API_KEY` environment variable and a list of handles in `direction/channels.txt`. Git ignores that folder, so nobody sees who you study. One channel costs about 5 units of the free daily quota of 10,000.

## What to do with the list

Take the **mechanism**, leave the **content**.

1. Watch the video and its channel's ordinary videos. What is different?
2. Write the difference in one sentence with no names in it. "It shows the result before explaining it" is a mechanism. "It is about that game" is a topic.
3. Look for the same mechanism in three unrelated channels. Found only once, it may be luck.
4. Ask your `DIRECTION.md` what you would do with that mechanism. If the answer could come from anyone, drop it.

## What the number does not tell you

- **Why.** A score shows that something happened. Your sentence in step 2 is a guess until you test it.
- **Shorts for certain.** The API does not mark them, so anything up to three minutes counts as one.
- **Views over time.** Old videos had longer to collect views. Compare videos of similar age before you conclude anything.
