> Exported 2026-12-20 from the claude.ai doc "Middle Watch Devlog: Series Plan and Video Outlines" (https://claude.ai/artifact/PVgVnCkaKL9fpDZDNu1xgk). The doc is the source while plans are still forming; re-export after edits.

# Middle Watch Devlog: Series Plan and Video Outlines

Dec 3, 2026 · @Scott Gottreu

## Series plan

The devlog lives on the existing Middle Watch channel as its own playlists. It covers three areas, the same three as the brand's Listen / Read / Play: the audio story and ambience pipelines, the novellas, and the games. A first season of 12 videos covers everything built so far, and later episodes follow each project as it ships.

**Playlists**

| Playlist | What goes in it | Season 1 videos |
| --- | --- | --- |
| Devlog: Listen | Story pipeline, voices, ambience, costs | 4 |
| Devlog: Read | Series canon and the Kindle novellas | 2 |
| Devlog: Play | Hedgerow Farm, Dockyard, the RPG To-Do App | 3 |
| Devlog (all) | Every devlog in release order, plus the channel intro, how the agents build it, and the "AI runs the channel" experiment | 12 |

**Format**

- 8 to 14 minutes each. Screen capture of the real tools (review UI, repo, game builds) with voiceover, plus short clips of the finished stories, ambience and games.
- Every video follows the same shape: the problem, what got built, one thing that went wrong, what it costs or what it changed, and what's next.
- One release every two weeks. That fits the roughly 5 hours a week of side time, and leaves room for the story and ambience uploads.
- Each video ends by pointing to the finished thing: a story episode, the itch.io page, the book.

**Guardrails for every episode**

- Nothing about the day job: no employer name, no work tools, and nothing recorded on work time or equipment.
- Say plainly that the content is made with AI, as the brand copy does. Tick YouTube's altered or synthetic content box when a video shows realistic generated voices or images.
- Keep secrets off screen: blur `.env` files, API keys, the oauth login in front of review.middlewatch.co, and the ElevenLabs and Higgsfield dashboards.
- Never show more than a short excerpt of a novella. While a book is in KDP Select, the full text can't appear anywhere else.
- Only show features that exist. Unbuilt ideas (the mining map, DLC packs, the isometric rework) go in a "maybe someday" segment, or stay out.

## Decisions to firm up

Seven choices shape every outline below. The outlines assume the suggested answer, so changing one means a quick pass over them.

- [x] **Whose voice narrates?** Suggested: your own voice. A devlog is about the maker, and a human voice sets it apart from the AI-narrated stories. The other option is an ElevenLabs voice with a script you write.
- [x] **Face on camera?** Suggested: no. Screen and voice only, with the Middle Watch amber-on-Prussian look for title cards.
- [x] **Maker framing.** The brand copy avoids "one-person studio" framing. A devlog is about the making by nature. Suggested: the devlog is the one place that talks about the maker, but it says "built with AI agents", never "made by one person".
- [x] **Real numbers in the cost video?** Suggested: show real API costs per story, but show revenue only as break-even yes or no, not dollar amounts.
- [x] **Separate channel later?** Suggested: stay on the one channel. Move the devlogs out only if they start pulling the story audience's recommendations off course.
- [x] **AI runs the channel: how much control?** Suggested: AI picks, writes and schedules; you approve each upload before it goes public; no money spent without you.
- [x] **Voice sessions on screen?** Decided: no audio from the voice sessions. You summarize each session in the voiceover, and the screen shows what it produced: the brief or design doc, the filled template, the issues or PR.

## Voiceover voice

Every devlog script is written in your own voice, following [Scott's Voice: Style Guide for a Writer Agent](https://claude.ai/artifact/WmNtWMUcBebF1Eu4zSLvCC) (repo copy: `story_pipeline/prompts/authors/scott-voice.md`; the doc wins if they differ). Any agent drafting a script gets that guide plus the notes below.

**Carry over from the guide**

- A fellow struggler, not an expert. Turn each lesson on yourself first, and hedge honestly ("I think," "I wonder if").
- Open on something that actually happened: a render that failed, a voice that said a name wrong, a playtest. Never open on a thesis.
- Then the turn ("It got me thinking"), then the diagnosis, often as symptom vs. root cause.
- Plain words, sentences around 13 words, contractions, the odd fragment for emphasis.
- Dry humor aimed at yourself, used sparingly. No hype words ("game-changer," "unlock," "awesome"), no exclamation marks.
- One metaphor per video, from your own world. Code and building fit the devlog best.
- End on a plain resolve or the next step, not a summary or "In conclusion."

**Adjusted for devlog voiceover**

- Written to be heard: one idea per sentence, numbers rounded, file names and code read out only when they matter.
- The "what went wrong" segment is where the confessional trait does the most work. Name the mistake plainly.
- Faith and Scripture stay out by default, since Middle Watch isn't framed as a faith channel. Add them only when a script calls for it.
- A closing question to viewers is fine here (the guide allows it for blog-style pieces), at most one per video.
- Read each script aloud before recording. It should sound like a thoughtful engineer telling a friend what he's been wrestling with.

## Production workflow

Agents gather the footage and assemble each video in ffmpeg. You record the voiceover first, and the visuals are cut to fit it. That way you never read against a clock.

1. **Script and shot list.** An agent drafts the script in your voice (see Voiceover voice) and splits it into segments. Each segment gets a shot list ("review UI, Casting page, click Run") and a target length ("about 90 seconds").
2. **Capture.** An agent gathers the shots. Browser-based tools (the review UI, Hedgerow Farm, the RPG app, Dockyard through Electron) are recorded with Playwright as clips and screenshots. Story, ambience and game footage comes from existing renders.
3. **Manual shots.** Anything an agent can't capture reliably is marked "manual" in the shot list: native apps such as the iOS simulator, and live moments such as a voice mispronouncing a name.
4. **Voiceover.** You record one take per segment, reading at your own pace. A bad line costs one segment, not the whole video.
5. **Assembly.** The agent measures each audio file and fits the visuals to it in ffmpeg: it holds stills, trims clips, and adds title cards and blur boxes over keys and dashboards. Then it renders the full video.
6. **Review.** The agent sends a rough cut. You give notes, it re-renders, and you approve before upload, the same as a story.

**Devlog review desk**

A devlog version of the review desk runs this workflow. It takes in two things for each episode: the logs of what happened, and your comments on them.

- **Logs in.** Git history, `clean-up.md`, job output from the review UI, test runs, and capture logs from the agents. These are where the real story of each build lives, including what went wrong.
- **Your comments.** You read the gathered logs on the desk and mark them up: what matters, what to cut, what you remember that the logs miss.
- **Script from both.** The script agent writes from the logs plus your comments, in your voice. Facts come from the logs and emphasis comes from you.
- **Same desk for review.** The shot list, the rough cut and each revision come back to the same page. Your comments there drive the next pass, the way Revise works for stories.

**Playtest version**

For the game episodes (Hedgerow Farm, Dockyard, the RPG To-Do App), the desk has a playtest version with a box to paste logs into. Paste in a playtest session, a balance report from the agents' playtests, or a test run, then add your comments beside it: what felt wrong, what was fun, which numbers changed. The script agent uses those logs and comments the same way, so the game episodes are built from real play rather than from memory.

## Running order

The season starts with the projects that already have the most footage, and puts each game episode next to that game's release. The AI experiment goes last, because it needs every pipeline working.

| # | Working title | Playlist | Week | Why it goes here |
| --- | --- | --- | --- | --- |
| 1 | What is Middle Watch? Listen, Read, Play | All | 0 | Sets up the channel and the series |
| 2 | From idea to upload: the AI story pipeline | Listen | 2 | Built and working; lots of footage |
| 3 | How the agents build it: dispatcher, builders and pull requests | All | 4 | Built and working; follows on from the story pipeline |
| 4 | Hedgerow Farm: a farm game built by agents | Play | 6 | Lines up with the itch.io browser release |
| 5 | Recasting every voice: moving to Eleven v4 | Listen | 8 | Timely: the old Default voices expire Dec 31, 2026 |
| 6 | Building a world: the North Star canon | Read | 10 | Sets up the novellas and the next audio series |
| 7 | What does an AI story cost? | Listen | 12 | Needs a few published stories in the ledger |
| 8 | Dockyard: designing a game by talking it through | Play | 14 | Early build, design story is already rich |
| 9 | Building the ambience pipeline | Listen | 16 | After the Higgsfield vs Gemini A/B test |
| 10 | One canon, two formats: the Kindle novellas | Read | 18 | After the agent rules split lands |
| 11 | The RPG To-Do App: built with AI, heading to iOS | Play | 20 | After the iOS build runs |
| 12 | I let AI run the channel for a week | All | 22 | Season finale; uses every pipeline |

Week counts from the first upload. If a project slips, swap it with the next one that is ready.

## Video outlines

Each outline gives the hook, the segments with rough minutes, what goes on screen, and what has to exist before recording.

### 1. What is Middle Watch? Listen, Read, Play

*About 6 min. All playlists.*

**Hook:** The middle watch is the nautical watch from midnight to 4am. This channel is built for that hour.

1. The name and the watch band on middlewatch.co, with the amber segment lit (1 min)
2. Listen: a 20-second clip of a story, then of an ambience (1.5 min)
3. Read: the North Star novellas coming to Kindle (1 min)
4. Play: Hedgerow Farm footage, a glimpse of Dockyard (1.5 min)
5. How it's made: AI agents with a human editing and approving every step, said plainly (1 min)
6. What the devlog will cover, and the playlists (30 sec)

**Before recording:** the landing page redesign picked (E, F or H) and live, so the intro doesn't show a page about to change.

### 2. From idea to upload: the AI story pipeline

*About 12 min. Listen.*

**Hook:** One story goes from a one-line idea to a finished YouTube video, and a human signs off at every gate.

1. The problem: narrated fiction takes days per episode by hand (1 min)
2. The three agents: ideator, writer and editor, and what each is told (2 min)
3. The canon: why shared state lives in a file, not in the agent's memory (2 min)
4. The review UI tour: outline, chapters, audio, designs, render, approve, publish. Show "Ask the ideator" (3 min)
5. Arcs: four episodes that each stand alone, plus the free fifth feature-length upload (1.5 min)
6. Where it still falls short: most of the current audiobooks need some editing by hand, and the narrator voice is generic and doesn't always pronounce names and words correctly. Play one mispronounced line and say plainly that it pulls the listener out of the story. That sets up episode 5 (1.5 min)
7. What went wrong: pick one real bug, such as the commit that missed `release.py` and left the repo broken for a day (1 min)
8. What's next and the link to the episode used as the example (1 min)

**On screen:** follow one real story, such as *The Cracked Beam*, through every stage.

### 3. How the agents build it: dispatcher, builders and pull requests

*About 12 min. All playlists.*

**Hook:** I don’t write most of the code anymore. I write requests, and a dispatcher and its builders turn them into tested pull requests. I still decide what ships.

1. The problem: about 5 hours a week, several repos, and agents left alone break things (1 min)
2. The cast: one dispatcher per repo and builder sessions, opened by `start-agents.sh` from `repos.txt` (1.5 min)
3. A request becomes issues: the brief-tool request split into five issues (#22 to #26). The dispatcher reads each back, and nothing is filed until you say “go” (2 min)
4. The builder: takes one issue, branches from `development`, writes tests first and opens a PR (1.5 min)
5. Review: a throwaway checkout, the full suite (about 2,560 tests), CI, a comment on the PR, the merge into `development`, and the issue closes (2 min)
6. Guardrails: the dispatcher never edits code and never touches `main`. When a builder passed along “Scott decided…”, the dispatcher held the merge until you confirmed it yourself (1.5 min)
7. What went wrong: the suite had 13 failures in a fresh checkout until #17 fixed them, and one merge failed after the next hand-off had already gone out (1 min)
8. Releases are yours: `release.sh` moves `development` into `main`, and `check-main.sh` flagged the one PR that went straight into `main` (1 min)
9. Close: voice is the front door. Ideas you talk through become the requests (30 sec)

**Before recording:** one release done with `release.sh`; one request recorded live from ask to merge (manual: terminal capture); `gh auth`, deploy keys and any `.env` blurred.

### 4. Hedgerow Farm: a farm game built by agents

*About 12 min. Play.*

**Hook:** A farm management game where an AI agent playtests the economy before a person does.

1. The game in 60 seconds: fields, jobs, workers, the market (1 min)
2. How it gets built: you set the design, coding agents write tests first, then the feature (2 min)
3. Design calls worth telling: no game over (harvest on credit, a forced land sale after 180 days); no meat products; bees and the pollination bonus (3 min)
4. Agent playtesting: the balance checks on each starting map, and one number it changed (2 min)
5. The maps: Arable estate, Run-down inheritance, Smallholding, Market garden, Dairy, Quarry (2 min)
6. Launch: the free browser version on itch.io and what feedback you want (1.5 min)
7. Maybe someday: the isometric look (30 sec)

**Before recording:** the itch.io page live; the script split into multiple files done, so the code on screen matches what ships.

### 5. Recasting every voice: moving to Eleven v4

*About 10 min. Listen.*

**Hook:** Six of the seven narrator voices are about to disappear, so every character needed a new one.

1. The news: ElevenLabs Default voices expire December 31, 2026 (1 min)
2. One voice for everything vs a voice per character: a before-and-after clip (2 min)
3. The Casting page: auditions run on each character's own line; verdicts cast, maybe or no (3 min)
4. The voice pool: keeping a record per arc of who was tried, for characters not yet written (1.5 min)
5. The Apply button: one click writes the choice into config, canon, outlines and manifests (1.5 min)
6. What went wrong: the Run button that looked like it did nothing (1 min)

**Before recording:** one arc fully recast and re-rendered, for the before-and-after.

### 6. Building a world: the North Star canon

*About 10 min. Read.*

**Hook:** A cozy sci-fi series with no aliens, no space battles and no chosen one. Here's what it has instead.

1. Juniper, Captain the beagle, and the North Star (1.5 min)
2. The route: Dorsey's, Okafor, Harrow, Lumen. A simple map graphic (2 min)
3. The story engine: every story turns on a delivery (1.5 min)
4. "Not this series": the tropes ruled out, and why rules help the agents (2 min)
5. Worldbuilding by talking: how the canon got built in voice sessions, one question at a time (2 min)
6. What's coming: the first arc (Nora's old route) and the Harrow novellas (1 min)

**Before recording:** the canon promoted, and portraits for Juniper and Captain generated.

### 7. What does an AI story cost?

*About 10 min. Listen.*

**Hook:** Every API call is logged, down to the cache reads. Here's what one 15-minute story actually costs.

1. Why track it: does each story pay for itself (1 min)
2. The ledger: per-call costs for Claude, Polly or ElevenLabs, Gemini and Higgsfield (2 min)
3. One story's bill, stage by stage: ideate, write, edit, record, design, render (3 min)
4. Where the money goes, and what cut it (prompt caching, fewer rewrites) (2 min)
5. Break-even: which stories paid for themselves, shown as yes or no (1.5 min)
6. What it means for what gets made next (30 sec)

**Before recording:** v4 pricing added to `rates.json`; at least three published stories with a month of revenue imported.

### 8. Dockyard: designing a game by talking it through

*About 10 min. Play.*

**Hook:** A container port game designed out loud, in voice sessions, before a line of code was written.

1. The pitch: run a dockyard for a day, five minutes of real time (1 min)
2. The crane puzzle: click a box, click where it goes; the pick list; take over by hand (2 min)
3. Ships, trains and trucks: each with pros and cons, and the box that's in the way (1.5 min)
4. Cutting scope: management with progression, not a true incremental; weekly upgrades only (2 min)
5. How a voice design session works: voice-prep builds a brief from the roadmap and saves it to the Project, you talk it through away from the desk, and the decisions come back as a design doc, then issues. Use the scope cut as the example of a call made out loud (1.5 min)
6. Art with Higgsfield: flat isometric pieces from generated reference renders (1 min)
7. What's next: chapter one as the free itch.io demo (1.5 min)

**Before recording:** a playable day with the crane moving boxes.

### 9. Building the ambience pipeline

*About 10 min. Listen.*

**Hook:** Three hours of candlelit rain, built from a design doc.

1. Two kinds of ambience: tied to a story, or standalone (1 min)
2. Sound: generating layers with ElevenLabs and mixing them in ffmpeg (3 min)
3. Picture: a still plus overlays such as candle flicker and snow (2 min)
4. The A/B test: Higgsfield vs Gemini, side by side, and which one won (2.5 min)
5. Its own review UI, separate from the stories one (1 min)
6. Link to the full ambience (30 sec)

**Before recording:** the A/B test run and one finished ambience published.

### 10. One canon, two formats: the Kindle novellas

*About 10 min. Read.*

**Hook:** The same world feeds a 15-minute audio story and a 30,000-word novella. The rules are not the same.

1. Why novellas: the Harrow farming stories need more room (1 min)
2. From a voice chat to a brief: you talk a novella idea through, the voice-brief skill fills in the template, parse-brief --check shows what’s missing, and the brief lands as a PR and on the Briefs page. What went wrong: Mirrorvale’s check came back with 7 errors before its canon could be written (1.5 min)
3. Global rules vs format rules: what changes between writing for the ear and for the page (2.5 min)
4. The human edit: you edit every chapter; the novella editor only suggests (2 min)
5. Publishing: KDP, the AI disclosure, and Kindle Unlimited exclusivity (2 min)
6. Short excerpt read aloud, then the link to the book (1.5 min)

**Before recording:** the agent rules split done; the first novella published or on pre-order. Settle whether audio side tales from a novella fit the Select terms.

### 11. The RPG To-Do App: built with AI, heading to iOS

*About 9 min. Play.*

**Hook:** A to-do list where finishing chores grows a pixel-art village.

1. The app at rpg.middlewatch.co in 60 seconds (1 min)
2. How it was built with AI, start to finish (3 min)
3. Going to iOS: local only, no accounts, a one-time price (2 min)
4. The mentor idea: a character that notices which stat is stalled and asks why (2 min)
5. Where to try it (1 min)

**Before recording:** the iOS build running in the simulator.

### 12. I let AI run the channel for a week

*About 14 min. All playlists.*

**Hook:** For seven days, AI agents choose what Middle Watch posts. You only press approve.

1. The rules: what the agents can do, what needs your approval, and no money spent without you (1.5 min)
2. Day by day: what got picked, written, rendered and scheduled (6 min)
3. What it got right, and what you would never have chosen (2.5 min)
4. The numbers for the week: views, retention, cost (2 min)
5. Verdict: what stays automated, what goes back to you (2 min)

**Before recording:** a week cleared on the calendar; the approval step tested; the week logged as it happens so the video can be cut from the log.

## Later ideas

Carried over from the first brainstorm (`devlog-ideas-2026-11-14.md`, deleted 2026-12-04; in git history) and not yet in this season:

- **Viewers vs the pipeline:** the comments pick a prompt and the episode is built from it.
- **Inside the RPG:** play the app on camera, with the bugs left in.
- **Farm manager meets fiction:** a story set on a farm run by Hedgerow Farm.
- **Middle Watch at 3 a.m.:** a moody late-night devlog.
