# How do you review what the AI made without drowning in it?

With one page that shows only what needs you. The desk is a private page on your own Claude account. It lists each piece with its media, what to look at and what is weak. It has no vote buttons: you talk the piece over with Claude, vote in your own words, and Claude writes the vote down.

Voting in the conversation is slower than a button, on purpose. A button collects a yes. A conversation collects the reason, and the reason is what improves the next piece.

## Set it up (instructions for Claude)

Do this only after the person said yes to the setup. It needs the artifact tools of a Claude account.

1. Publish `harness/desk/index.html` as a new artifact (`publish_files`, title "Approval desk"). A new artifact is private to its owner. Leave it that way.
2. Declare what the page uses: `declare_capabilities` with `{"db": {}, "assets": {}}`.
3. Save the slug in `.desk.json` at the root of the repository, as `{"slug": "..."}`. Git ignores that file.
4. Add the first card, the lamp contact sheet: `upload_asset` for the image, then `db_write` for the card. The fields are in [CARD.md](CARD.md).
5. Give the person the link and ask for a vote on the lamp, so the whole loop runs once.

No artifact tools? Write `{"slug": null}` in `.desk.json`, keep the same cards as JSON files in `runs/desk/` and show them in the conversation. The rules stay the same.

## Everyday use

- **New piece:** gates pass, fresh-eyes review answered, then the card.
- **Vote:** read the card again (`db_get`), then write both documents in one `db_write`: the card's new status and one entry in `votes` with the person's exact words.
- **New version:** new card, new id. The old card keeps its judgment and gets `replaced_by` with the new id, so it leaves the queue.
- **Room:** the desk has limited storage. Upload a light preview and put the path of the full file in `files`.
