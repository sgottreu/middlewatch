# Mirrorvale: voice call sheet

Scott settled most of this sheet on a voice call on 25 December 2026. His answers and the full bible draft are at the end, ready to go into the repo. The brief to update is `briefs/mirrorvale.md` in the middlewatch repo.

## For the agent updating the repo

1. Branch from `development`.
2. The book is now titled The Bookbinder’s Winter. Rename the brief with `git mv briefs/mirrorvale.md briefs/the-bookbinders-winter.md`, and change its first heading to `# The Bookbinder's Winter: Story Brief`. The village and the bible are still called Mirrorvale, so the bible’s file and folder names don’t change.
3. Update `briefs/the-bookbinders-winter.md` with the “Call answers” section below. Add `bible: mirrorvale` to its header. Change only what the answers cover, and leave Claude’s other suggested chapter ideas marked “Suggested”.
4. Create `bibles/mirrorvale/mirrorvale.draft.md` from the “Bible draft” section below, copied exactly.
5. Run `python3 -m novella_pipeline.cli parse-brief --check briefs/the-bookbinders-winter.md` and `python3 -m story_pipeline.cli bible missing mirrorvale`.
6. Commit both files and open a pull request. Don’t promote the bible until Scott says so.

Both checks passed on 25 December. The brief check still reports that the writer has no bible, which is expected until the draft is promoted. The only recommended item the bible lacks is Story Ideas.

## How to run this call

- Start when Scott says: “Go through the Mirrorvale call sheet with me.”
- Work through the parts in order, one question at a time. Keep turns short, and don’t read lists or headings aloud.
- Record only what Scott says. Don’t invent details or fill a gap with a guess.
- If he asks for ideas, offer two or three and record only the one he picks.
- If he has no answer, mark it “open” and move on. Rough answers are fine.
- Facts under “Already in the brief” are settled. Use them as background, and don’t ask about them again unless Scott brings them up.
- When he’s done or wants to stop, write out the answers in the shape at the end of this sheet.

## The story in brief

Della, a travelling bookbinder, is hired by the wizard Aldous Penhallow to find and restore an old book in Mirrorvale’s half-ruined village library. The librarian, Ottoline “Otty” Brightwell, has died, and the council plans to sell the building in spring. Della means to stay a week and stays the winter. It’s a cozy fantasy short novel that feels like the early 1800s, told mostly from Della’s side in past tense.

## Part 1: The five main characters

For each one, ask for gender, appearance and usual dress. For Della and Tobin, also ask for station, meaning their social position in the village.

### Della

- **Already in the brief:** travelling bookbinder, 41. Educated, but not intellectual sounding. Gets flashes and memories from books, and hides it. Referred to as “she”. Outdoors she wears a long wool coat with deep pockets, sturdy boots and a scarf, and carries a leather satchel. At work it’s a plain dark dress with rolled-up sleeves, no apron. She’s ordinary-looking, with black hair showing a few grey strands, pulled back with no fuss, and occasionally wears spectacles when working.
- **Ask:** What’s her station, as a travelling tradeswoman?

### Aldous Penhallow

- **Already in the brief:** wizard, 57, lives just outside the village. A little intellectual and a little odd. Grieving Otty more than he understands. Referred to as “he”. Lives by himself. A little taller than average, stocky and slightly pudgy, with greying brown hair in a small ponytail and a close-cut beard. Wears a comfortable sweater and trousers, never robes.
- **Ask:** Nothing left to ask.

### Hester Doyle

- **Already in the brief:** innkeeper, 37, widowed when her son Kit was small. Common, but well spoken. Referred to as “she”. A little on the petite side, with auburn red hair worn down. Wears utilitarian tavern-keeper’s clothes: a plain, sturdy work dress and an apron.
- **Ask:** Is she hiding anything? This one is optional.

### Jory Flint

- **Already in the brief:** blacksmith, 46, with an apprentice, Ned. A little blunt, but friendly. Hides that he can’t read and write well. Referred to as “he”. Average height, somewhat muscular in the upper body, with brown hair streaked with grey and a close-cut goatee. At the forge, wears a blacksmith’s apron over a short-sleeved shirt.
- **Ask:** Nothing left to ask.

### Tobin

- **Already in the brief:** carpenter, 44. Makes nice things that bring joy to people. More educated than most in town, but less than Della. Becomes her friend and hiking companion; any romance is left for later. A man of average height and build, with blond hair in a short ponytail. In the workshop he wears a long-sleeved shirt to keep the wood dust off.
- **Ask:** What’s Tobin’s station? Is Tobin hiding anything? That last one is optional.

## Part 2: Two undecided owners

1. **The map book.** It shows a path nobody remembers, and leads to the hike where Della sees how the village got its name. Settled: it’s Tobin’s, handed down in his family, which gives him a reason to suggest the hike.
2. **The child’s storybook.** Settled: it has no known owner. It was just in the library, and nobody knows where it came from. It was never finished, and the village makes up the rest together. Nobody has heard the story before. It’s about Mirrorvale itself, written long ago for the village’s children, and Della feels the author’s love for the place when she mends the spine. That’s why the village wants to finish it: it’s their own story.

## Part 3: Standalone or series

Settled: Mirrorvale gets its own bible, even if it stays a single book, so the writer has the character details and the facts to keep. Don’t ask this again.

Settled, the Story Engine: someone brings Della a damaged book, or asks for a new one, and the work uncovers something its owner needs to face or share. Each book is somebody working through something, whether it’s for somebody else or just for themselves. It isn’t always grief: Jory wants to make sure he passes on his knowledge.

Carry on with the questions below. Skip any that only matter for later books if Scott wants to keep it to one.

### What the bible template still needs

The genre is already settled as fantasy. Anything marked “Suggested” is Claude’s idea, so record it only if Scott picks it.

1. **Series name.** Is the series simply called Mirrorvale, or something else?
2. **Kinds of story.** Cozy is settled. Should later books also be able to lean toward slice of life, mystery, romance, folk tale or portal?
3. **What this series never does.** Settled: no dark lords or wars, no chosen ones, no quick or effortless magic.
4. **Story patterns to leave out.** The fantasy guide offers these to every series. Settled, all six are left out:
   - The bargain: a favour now for a price named later
   - Magical debt: power taken on credit
   - The cursed object: a thing that works exactly as promised, which is the problem
   - Seasonal court: a power that changes hands on a calendar
   - The misread prophecy: a prediction understood backwards
   - The cost written on the body: magic that permanently takes years, memory or sleep
5. **Story ideas.** What could later books be about? The five books set aside in the Author’s Notes could be seeds: the schoolteacher’s class register, the shepherd’s daughter’s weather sayings, the council chair’s book on the library’s founding, the choir’s songbook and the midwife’s notebook. Ask which ones he’s happy for the outlining agent to see, since it can’t see Author’s Notes.

### Series notes for the novels

These are optional. Take them if Scott has an answer.

1. **Series arc.** What slowly changes across the books? The brief leaves a possible Della and Tobin romance for later.
2. **Point of view.** Book one follows Della in past tense. Is that the default for every book?
3. **Length.** Book one is 50,000 to 60,000 words. Is that the target for the others?
4. **Timeline.** Book one covers one winter and ends in spring. When would book two start?
5. **Groups.** Who sits on the village council, and does any other group matter in Mirrorvale?

## Part 4: Canon

Canon means the facts that must stay true in every book. These all come from the brief. Ask Scott whether any of them should *not* be locked, a few at a time, then ask what’s missing.

**People**

- Otty Brightwell was the librarian. She died about a year before Della arrives. She and Aldous were friends.
- Kit is Hester’s teenage son. His father, Edmund Doyle, died when he was small.
- Ned is Jory’s apprentice.
- Gideon and Rosie Tamworth are married farmers with children.

**Places**

- Mirrorvale is a hill village. Its inn, kept by Hester, is the Millstone Inn. Aldous lives just outside it and has his own library.
- From the ridge, the river can be seen lying still as a mirror, which explains the village’s name.

**Magic and the world**

- Books keep a faint memory of their readers, and a skilled binder can feel it in the spine.
- Mending a book partly restores what it meant to the people who read it.
- Wizards learn from spellbooks. Magic takes study, and a big spell leaves them tired and hungry.
- Printing presses exist. Della writes the books she creates by hand.

**Then ask:** Is there anything else that must never change?

## Part 5: Suggested chapter ideas

These are Claude’s suggestions, not Scott’s. For each one, ask: keep, change or cut?

1. **Arrival:** Della tells everyone she’s only here for a week.
2. **Hester’s journal:** the reader sees Della’s first flash, and she covers it up.
3. **Otty’s shelves:** Della learns the council means to sell in spring.
4. **Letters with Aldous:** he keeps finding reasons not to come to the library.
5. **Silas and the mill pond:** the ledger proves something smaller and kinder than he hoped.
6. **First snow:** the week is long past, and the village uses the library as a meeting place for the first time since Otty.
7. **A visit to Aldous:** Della notices what he doesn’t say about Otty. Settled: this is where she first tells someone about her flashes. He’s a magic user, so it doesn’t carry the stigma it would with ordinary people. Still to ask: does her telling him get him to open up about Otty?
8. **Ianthe’s pressed flowers:** Della sees her own old life in Ianthe as she goes.
9. **The child’s storybook:** settled and changed. The book was never finished, and the village makes up the rest together. They aren’t remembering it. The children recognise the ridge, the mill and the still river, so the village is finishing its own story while it fights to save the library. This is where Della tells the whole village about her flashes, having already told Aldous and grown more comfortable with people knowing.
10. **Jory’s manual:** Della works out that he struggles to read and write, and keeps it to herself.
11. **Restoring the grimoire:** it’s the hardest job, because Otty’s memories in it stay with Della.
12. **Spring:** the book closes on Della at the inn, answering a newcomer’s question about the way to the library.

## Part 6: Supporting cast, if there’s time

One quick line each is enough: age, and one thing you’d notice about them. The seven are Otty, Kit, Gideon, Rosie, Silas Dunham (the old man with the mill pond ledger), Ned and Ianthe (the traveller with the pressed flowers).

Then ask which of them would come back in later books. Each one who does belongs in the bible’s recurring cast, so also ask for gender where it isn’t clear, station, appearance and usual dress.

## Call answers

These are the changes to make to the brief. “Open” means Scott hasn’t settled it, so leave it out or keep it marked as undecided.

```markdown
# Mirrorvale: call answers

## Header
- Title: The Bookbinder's Winter (was: Mirrorvale)
- File name: the-bookbinders-winter.md
- Add: bible: mirrorvale

## Main characters (add looks and clothes to each entry)
- Della: female.
  - Looks: ordinary-looking, average build; black hair with a few grey strands, pulled back with no fuss; spectacles occasionally when working
  - Wears: on the road or outdoors, a long wool coat with deep pockets, sturdy boots, a scarf, and a leather satchel for her tools; at work, a plain dark dress with the sleeves rolled up, no apron
- Aldous: male. Lives by himself.
  - Looks: a little taller than average, stocky and slightly pudgy; greying brown hair in a small ponytail, close-cut beard
  - Wears: a comfortable sweater and trousers, never robes
- Hester: female. Widow of Edmund Doyle, who died when their son Kit was small.
  - Looks: a little on the petite side; auburn red hair worn down
  - Wears: utilitarian tavern-keeper's clothes, a plain, sturdy work dress and an apron
  - Hiding: open
- Jory: male.
  - Looks: average height, somewhat muscular in the upper body but not hugely so; brown hair streaked with grey, close-cut goatee
  - Wears: at the forge, a blacksmith's apron over a short-sleeved shirt
- Tobin: male.
  - Looks: average height and build; blond hair in a short ponytail
  - Wears: in the workshop, a long-sleeved shirt to keep the wood dust off
  - Hiding: open

## Facts to add or change
- Otty died about a year before Della arrives.
- The inn is the Millstone Inn, kept by Hester.
- The journal in chapters 1 and 2 belonged to Edmund Doyle.
- Wizards wear ordinary clothes, not robes.
- A big spell leaves a wizard tired and hungry (was: worn out).

## Story items
- Map book: Tobin's, handed down in his family. It gives him a reason to suggest the hike with Della.
- Storybook: replaces "a child's storybook with half its pages missing".
  - What it is: a children's storybook about Mirrorvale itself, never finished
  - Whose it is: nobody's; it was just there in the library, and nobody knows where it came from
  - Its story: someone long ago was writing it for the village's children. Nobody in the village has heard the story before
  - In the book: Della feels the author's love for the place in the spine, and the village makes up the rest together. They aren't remembering it
- Remove the "Still to decide" line about the map book and the child.

## Chapter ideas
- 8, A visit to Aldous: Della tells him about her flashes, the first time she tells anyone in the story. He's a magic user, so it doesn't carry the stigma with him that it would with ordinary people.
  - Suggested (open): her telling him is what gets him to start talking about Otty.
- 10, The map book and the hike: Tobin's family map book shows the path, and he and Della follow it.
- 12, The unfinished storybook (was The child's storybook): drop the suggestion about each person remembering the story differently. The children recognise the ridge, the mill and the still river, so it's about Mirrorvale. By now Della is more comfortable with people knowing, so she tells the whole village about her flashes. They make up the rest together, finishing their own story while they fight to save the library.
- All other "Suggested" lines: open, leave as they are.

## Series
- Own bible: yes, even if it stays one book
- Story Engine, Not This Series and Exclude tropes: settled, in the bible draft
- Series name: Mirrorvale for now; not confirmed
- Later titles: follow the pattern The Bookbinder's X. They might be seasons, or another arc might be something else
- Story ideas, series arc, timeline, council and other groups: open

## Supporting cast
- Ages, details and who comes back: open
```

## Bible draft

Save this as `bibles/mirrorvale/mirrorvale.draft.md`. Looks and clothes appear twice on purpose: the separate fields only reach the image model, and the writer reads the paragraph.

```markdown
# Mirrorvale: Series Bible (Working Draft)

Genre: fantasy
Series: Mirrorvale
Subgenres: cozy
Exclude tropes: The bargain, Magical debt, The cursed object, Seasonal court, The misread prophecy, The cost written on the body

## Premise

Mirrorvale is a hill village where books keep a faint memory of the people who read them. Della, a travelling bookbinder, comes for a week to find and restore an old book for the wizard Aldous Penhallow, and stays the winter mending the village's books. The village library has been half-ruined since its librarian, Ottoline "Otty" Brightwell, died, and the council plans to sell the building in spring.

## Story Engine

Someone brings Della a damaged book, or asks her to make a new one, and the work uncovers something its owner needs to face or share. Each book is somebody working through something, whether it's a gift or a resource for somebody else or just for themselves. It isn't always grief: Jory the blacksmith isn't grieving, he wants to make sure he passes on his knowledge. In the first book, the search for Aldous's grimoire is the thread that runs through the whole story, and mending it makes him face his grief for Otty.

## Not This Series

- No dark lords or wars.
- No chosen ones.
- No quick or effortless magic. It takes study and preparation, and it leaves people tired and hungry.

## Canon

- Mirrorvale is a hill village.
- From the ridge, the river can be seen lying still as a mirror, which explains the village's name.
- Aldous Penhallow lives just outside Mirrorvale and has his own library.
- Otty Brightwell was the village librarian. She died about a year before Della arrives. She and Aldous were friends.
- Hester Doyle keeps the village inn, the Millstone Inn.
- Kit Doyle is Hester's teenage son. His father, Edmund Doyle, was Hester's husband and died when Kit was small.
- Ned is Jory Flint's apprentice.
- Gideon and Rosie Tamworth are married farmers with children.
- There is a children's storybook in the library that was never finished. Nobody knows where it came from; it was just there. Nobody in the village has heard the story before, so when they finish it together they are making it up, not remembering it.
- The unfinished storybook is about Mirrorvale itself: the ridge, the mill and the still river are in it. Someone long ago was writing it for the village's children. When Della mends the spine she feels the author's love for the place.
- Books keep a faint memory of their readers, and a skilled binder can feel it in the spine.
- Mending a book partly restores what it meant to the people who read it.
- Wizards learn from spellbooks. Their magic takes study and preparation, and a big spell leaves them tired and hungry.
- Printing presses exist, and not everything in the library is handwritten. Della writes the books she creates by hand.

## Setting

A hill village and the country just around it: the library, with its leaking roof and mouldy shelves; the Millstone Inn; Aldous's house; and the ridge above the river. It feels like the early 1800s. The wider region is left open for now.

### Technology

It feels like the early 1800s. Printing presses exist.

### Magic

Books keep a faint memory of their readers, and a skilled binder can feel it in the spine. Mending a book partly restores what it meant to the people who read it. Sometimes the memories stay with Della: it isn't like being told something she can forget. Wizards are the bookish magic users who learn from spellbooks. They wear ordinary clothes, not robes. Their magic takes study and preparation, and a big spell leaves them tired and hungry.

## Recurring Cast

### Della

- Gender: female
- Age: 41
- Station: travelling bookbinder
- Appearance: An ordinary-looking woman of 41, average build, black hair with a few grey strands showing, pulled back simply with no fuss. Occasionally wears spectacles when working.
- Dress: On the road or outdoors, a long wool coat with deep pockets, sturdy boots, a scarf, and a leather satchel for her tools. At work, a plain dark dress with the sleeves rolled up, no apron.

Wants a rest from travelling, and work that feels safer after her last couple of contracts. Gets flashes and memories from the books she mends and hides it, because it always makes things awkward. In the first book she tells Aldous first, when she visits his house; he's a magic user, so it doesn't carry the stigma with him that it would with ordinary people. She grows more comfortable with the idea of people knowing, and then tells the whole village over the unfinished storybook. Educated, but not intellectual sounding. Ordinary-looking, average build, with black hair showing a few grey strands, pulled back with no fuss; occasionally wears spectacles when working. Outdoors, a long wool coat with deep pockets, sturdy boots, a scarf and a leather satchel for her tools; at work, a plain dark dress with the sleeves rolled up, no apron.

### Aldous Penhallow

- Gender: male
- Age: 57
- Station: wizard, living just outside the village
- Appearance: A man of 57, a little taller than average, stocky and slightly pudgy, with greying brown hair pulled back in a small ponytail and a close-cut beard.
- Dress: A comfortable sweater and trousers. No robes.

Lives by himself, and has avoided the village since Otty died. Wants the grimoire and, underneath, to work through grief he doesn't fully recognise as grief. Hides how much losing her affected him. Speaks a little intellectually and a little oddly, with his own quirks, because he doesn't spend much time around people. A little taller than average, stocky and slightly pudgy, with greying brown hair in a small ponytail and a close-cut beard. Wears a comfortable sweater and trousers, never robes.

### Hester Doyle

- Gender: female
- Age: 37
- Station: innkeeper
- Appearance: A woman of 37, a little on the petite side, with auburn red hair worn down.
- Dress: Utilitarian tavern-keeper's clothes: a plain, sturdy work dress and an apron.

Widowed when her son Kit was small. Wants Kit to know more about his dad, and to keep the inn running so she can pass it down to him. Common, but still well spoken. A little on the petite side, with auburn red hair worn down. Wears utilitarian tavern-keeper's clothes: a plain, sturdy work dress and an apron.

### Jory Flint

- Gender: male
- Age: 46
- Station: blacksmith
- Appearance: A man of 46, average height, somewhat muscular in the upper body from smithing but not hugely so, with brown hair streaked with grey and a close-cut goatee.
- Dress: At the forge, a blacksmith's apron over a short-sleeved shirt.

Has an apprentice, Ned, and wants to pass on his knowledge to the next generations. Hides that he can't read and write well. Common, maybe a little blunt, but still friendly. Average height, somewhat muscular in the upper body from smithing but not hugely so, with brown hair streaked with grey and a close-cut goatee. At the forge, wears a blacksmith's apron over a short-sleeved shirt.

### Tobin

- Gender: male
- Age: 44
- Station: carpenter
- Appearance: A man of 44, average height and build, with blond hair pulled back in a short ponytail.
- Dress: In the workshop, a long-sleeved shirt to keep the wood dust off.

Wants to keep making nice things that bring joy to people. A little more educated than others in town, but not as much as Della. Becomes Della's friend and goes on hikes with her; any romance is left for later. Owns the map book, handed down in his family, which shows a path nobody remembers and gives him a reason to suggest the hike. Average height and build, with blond hair pulled back in a short ponytail. In the workshop, wears a long-sleeved shirt to keep the wood dust off.

## Open Questions

- Whether any canon line above should not be locked.
- Whether the reader ever learns who wrote the storybook.
- Whether Della telling Aldous about her flashes gets him to start talking about Otty.
- Which supporting characters recur: Kit, Gideon, Rosie, Silas Dunham, Ned, Ianthe.
- Still to write: Story Ideas.

## Author's Notes

Books tabled for later:

- The schoolteacher's forty-year class register
- The shepherd's daughter's book of weather sayings and star charts
- The council chair's book about the library's founding
- The choir's worn-out songbook
- The midwife's notebook of every birth in the village
```
