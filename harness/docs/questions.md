# Questions people ask about making videos with AI

Each answer starts with the short version. The principles come from daily work on a real channel. The examples are invented.

- [How do you get quality instead of quantity when you make content and animation with AI?](#how-do-you-get-quality-instead-of-quantity-when-you-make-content-and-animation-with-ai)
- [What does the person do, and what does the AI do?](#what-does-the-person-do-and-what-does-the-ai-do)
- [How do you keep your own voice when an AI writes with you?](#how-do-you-keep-your-own-voice-when-an-ai-writes-with-you)
- [How do you review what the AI made?](#how-do-you-review-what-the-ai-made)
- [Should you tell people that you used AI?](#should-you-tell-people-that-you-used-ai)
- [How much does it cost?](#how-much-does-it-cost)
- [What will this harness not do?](#what-will-this-harness-not-do)

Answered in the folder where the work happens:

- [How do you coordinate several AI sessions?](../COORDINATOR.md)
- [How does an AI animate in Blender without broken geometry?](../blender/README.md)
- [How do you review the queue without drowning in it?](../desk/README.md)
- [How do you find what works without copying it?](../mining/README.md)
- [How do you decide what video to make next?](planning.md)
- [How do you keep an AI from stating things that are not true?](facts.md)

## How do you get quality instead of quantity when you make content and animation with AI?

Spend the time the AI saves you on judging, not on publishing more.

AI makes attempts cheap. It does not make attention cheap, neither yours nor the viewer's. So let it try many times, and let almost none of it out:

1. **Decide what only you can decide first.** Write your direction down before the first script. Without it, the AI fills the gap with the average of everything it has seen, and the average is what looks generic.
2. **Fix the story in grey.** Simple shapes with real timing show whether an idea works. Beauty hides a weak idea and costs a hundred times more to change.
3. **Let machines check what machines can check.** Broken geometry, black frames and frozen pictures never need a person.
4. **Look at the finished thing once, at normal speed, as a viewer.** If you would not notice a flaw that way, do not spend a day on it. If you got bored, no detail will save it.
5. **Say no and write down why.** The reasons are the most valuable file in your project. They become the brief of the next piece.

## What does the person do, and what does the AI do?

The person decides what is worth making and whether it is good. The AI builds, measures, compares and remembers.

| The person | The AI |
|---|---|
| Direction, taste, jokes, memories | Drafts, models, animation, renders |
| The yes or no on each piece | Checks before the piece reaches the person |
| Whether and when to publish | A record of every vote and its reason |

When the AI starts deciding what is good, everything starts to look alike.

## How do you keep your own voice when an AI writes with you?

Speak first, and let it write second. Record yourself explaining the idea to a friend, then give the AI the transcript. Ask it to cut, not to rewrite.

Three tests for a finished script:

- **Swap test.** Could another channel read this script without changing a word? Then it is not yours yet.
- **Mouth test.** Read it aloud. Where you stumble, the sentence was written, not said.
- **Source test.** Point to the line that came from your life. If there is none, go back to your direction.

## How do you review what the AI made?

In three layers, from cheap to expensive, and never by whoever built it.

1. **Checks** find what is broken: `harness/blender/gates.py` before the render, `harness/gates/frames.py` after it, `harness/gates/video.py` on the finished file.
2. **Fresh eyes** find what is unclear. Give a second agent the brief and the pictures, but not the builder's opinion. An agent that is told "this fixes the hand" will see a fixed hand.
3. **You** decide if it is good.

Ask for evidence instead of confidence. "It passes" means little. "It passes these three checks on these eighteen frames, and here is the sheet" can be verified.

## Should you tell people that you used AI?

Yes, plainly and without making it the subject. Follow the disclosure rules of the platform you publish on, and do not build a style on hiding it. People forgive a tool. They do not forgive being fooled.

## How much does it cost?

The programs here are free: Blender, Python and this code. You pay for the AI and for your time. The harness has no fixed price per video, because length, retries and the model you choose change it many times over, so measure your own:

- Write down time and tokens per video from the first one.
- Split your tokens before the week starts, with brakes. [COORDINATOR.md](../COORDINATOR.md) has an example.
- Use a small model for simple checks and a large one for direction and final review.
- Render few and small frames until the animation is right. The example renders one frame in four.
- Drop any stage that has not changed a result in ten videos.

## What will this harness not do?

- **It will not make you interesting.** It gets you to a technical level. Everyone will reach that level.
- **It will not recreate Lacuna,** the author's character, or the author's channel. They are not in this repository, and the instructions tell Claude to say no.
- **It will not publish for you.** It stops at your yes, and the yes for the piece is separate from the yes for publishing.
- **It will not promise views.** It helps you make something worth watching and find out what happened.
