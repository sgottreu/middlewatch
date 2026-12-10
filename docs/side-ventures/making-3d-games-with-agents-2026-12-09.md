# Making 3D games with agents: options and pipeline

9 Dec 2026

## Summary

This note sums up the options for building 3D games with an agent doing most of the work. It applies to any of the game projects, not one in particular.

- **Engine:** Three.js in the browser for isometric or top-down 3D. Godot when you need a real engine: first person, desktop builds, heavier scenes. Avoid Unity for agent-driven work.
- **Models:** mix AI-generated models (Hunyuan3D LowPoly through Higgsfield won the earlier bake-off) with bought or free low-poly packs. Use packs where a good one exists, and generate only what's missing.
- **Consistency:** run every model, generated or bought, through one Blender script that maps its colours onto a shared palette, so the whole game looks like one set.
- **Approach:** prove the game loops in a quick 2D or browser build first, then move the proven design into 3D.

## Engines

The deciding question is how much of the work lives in plain text files, because that's what an agent can read, write and diff.

| | Three.js (browser) | Godot | Unity |
|---|---|---|---|
| Agent fit | Good: plain JavaScript | Good: GDScript and scene files are plain text | Poor: much of the work is in the editor and in files that aren't plain text |
| Best for | Isometric or top-down 3D that runs in a browser | First person, larger scenes, desktop builds | Not recommended for agent-led work |
| Shipping | A web page; itch.io or a site | One-click exports for Windows, Mac and Linux, plus web | Full platform range |
| Model formats | glTF | glTF, FBX, OBJ, Blender files | FBX and its own packages |
| Weak spot | You build more yourself: physics, scenes, tools | An agent can't easily see the running game, so you do more of the visual checking | Agents can't drive the editor |

**Three.js notes, from the Hedgerow Farm work.** An orthographic camera locked at the isometric angle gives a 3D look without letting the camera rotate. Models load as glTF. Clicks are worked out by casting a ray from the mouse into the scene. Agents write this code well. The hard part is getting a consistent set of models, not the code.

**Godot notes.** Scenes, scripts and resources are text, so an agent can build most of a game without opening the editor. The gap is verification: screenshots from headless runs help, but whether something looks and feels right still needs a person playing it.

## Models: generate or buy

### AI generation

- **Winner of the earlier bake-off:** Hunyuan3D LowPoly through Higgsfield, best on style and cost. The combine, tractor and trailer were tested live in Three.js.
- **Moving parts:** the generator can't split a model into parts. Generate moving parts, such as an auger, separately and join them with a script, which also matches their tints.
- **Part splitting:** Meta's SAM 3 was tried for this and ruled out.
- **Details:** the full write-up is the 3D model pipeline doc in the farm repo, next to the Unity and Godot notes.

### Model packs

Buying or downloading packs saves on generation credits, and works well for common props: fences, crates, barrels, rocks, trees, buildings.

- **Formats:** Unity packs usually arrive as a .unitypackage. Inside are ordinary FBX models and texture images, which can be pulled out and used in Godot or Three.js. Packs sold as glTF or FBX drop straight in.
- **What doesn't carry over:** Unity materials, shaders, prefabs and scripts. The meshes and textures come across fine, but the look may need rebuilding in the new engine. In Godot that is mostly plain text, so an agent can do it.
- **Licences:** Unity's own support page says Asset Store assets can be used in other engines as long as you follow the Asset Store EULA, and that you can't resell or share them as downloadable files from your project. Assets published by Unity itself, packs marked as restricted, and packs with a publisher's own licence can have different rules, so check each pack's page before relying on it. Source: https://support.unity.com/hc/en-us/articles/34387186019988-Can-I-use-assets-from-the-Asset-Store-with-other-engines
- **Engine-neutral sources:** Kenney and Quaternius give away low-poly models, many as glTF. Synty sells large low-poly packs, including versions for other engines. Itch.io has many cheap farm and steampunk packs.

### Rule of thumb

Pick one family of models as the base style. Use packs for generic props and generate only what's specific to the game, such as its signature machines. Mixing makers can look patchy, which the next section addresses.

## A uniform look: the Blender palette pass

Blender can run scripts from the command line with no window, so an agent can batch-process every model.

1. **Make one palette.** A small image, say 16×16 pixels, holding the game's colours. Every model will take its colours from this one image.
2. **Remap each model.** A Blender script reads each model's materials or texture colours, finds the nearest palette colour for each, points the model's UVs at that palette cell, and replaces its materials with one shared palette material.
3. **Export to glTF** for Three.js or Godot.
4. **Check it.** The same script renders a thumbnail of each model so the set can be compared side by side.

What this gives you:

- Generated models and models from different packs end up in the same colours.
- Changing the look of the whole game, for a season or a night palette, means editing one image.
- Draw calls stay low, since everything shares one material.

It works best for flat-shaded low-poly styles. Detailed hand-painted textures lose their detail when remapped, so keep those packs as they are or avoid them.

## First person vs isometric

Godot handles full first-person 3D: walking, mouse look, and interacting by looking at things are standard and agents write that code well. What changes is everything around the camera.

- **Models up close.** From an isometric distance, rough low-poly models look fine. In first person you stand next to the barn and the tractor, so poor textures and odd shapes show.
- **More to build.** Collision so you can't walk through walls, lighting and a sky, ground detail, and a way to interact by looking.
- **More testing by you.** Whether it feels good to walk around is hard for an agent to judge.

### Case: the steampunk farming game

First person suits this game's main idea, that the player stays hands-on: walking up to the boiler, shovelling coal, cranking a jammed harvester. The clanking machines would feel good up close.

Odd jobs would become trips: walking down the lane to the smithy to work the bellows, or carting stone up to the chapel, while crows and jams pile up back on the farm. The village would become a real place.

The hard part is the incremental side. Today the player sees the whole field at once, queues jobs and spots trouble at a glance. In first person you can't see the crows on the far side of the farm. That would need:

- sounds and alarm bells that point to trouble;
- possibly an overhead planning view you can switch to;
- a rethink of the job queue, since the player would do each job in person.

## Suggested path

1. **Prove the loops in 2D or the browser.** Keep iterating on the browser alpha while it's quick to change.
2. **Pick the engine by view.** Isometric or top-down: Three.js. First person or a large world: Godot.
3. **Choose a base model style.** Pick one pack family that fits, and list the props it covers.
4. **Fill the gaps.** Generate only the signature pieces with Hunyuan3D LowPoly, and join moving parts by script.
5. **Run the palette pass on everything,** then check the thumbnails side by side.
6. **Build a small 3D slice first:** one field, one machine, one walk-and-interact loop, then play it before going further.

## Open questions

- Which pack family fits the steampunk look, and does it cover farm buildings and machines?
- Is first person the target for the steampunk game, or an optional view alongside an overhead one?
- How should the agent check visuals in Godot: headless screenshots, or a short capture you review?
