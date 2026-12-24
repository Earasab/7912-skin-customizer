# 7912's osu!mania Skin Design Experience

> Documentation language: [English](7912-osu!mania-skin-design-experience-en.md) · [简体中文](7912的osu!mania%20皮肤设计经验帖.md) · [Project overview](README.en.md) · [中文总览](README.md)

> A general summary of experience for **players / skin designers** (programming implementation omitted). Overall, the content is very accessible and easy to understand, but it goes into detail on some small usage-level details that others may not necessarily notice.
> The main body is **§I Design Specifications**—the part that truly explains “why this design is done this way”; what follows is layout geometry, H/L/T technical notes, common phenomena and a quick reference for values.
> Many predecessors have already tried their hand at skin “beautification”, but no one has yet gone all the way down the road of “practicality”. This skin aims to propose several concepts that have long existed but have not been formally introduced and established within the community—**Tap–LN colour separation (rice-and-noodle colour separation), head–body colour separation, per-lane colouring, Fixed Lane, Fixed Playfield**… I hope more players will realise that many details can actually be optimised.

> **About this document**: This is a design experience post centred on the **7912 v1.5 skin**—it introduces, item by item, “why each element of this skin is designed this way”, while also hoping that the ideas within can serve as a general reference for other skin authors and players.
> Therefore, the scheme names and preset names in the text (such as **For Mapper / For NEW players / LN- square**) are taken directly from this skin as examples. For player-facing content such as “how to use this skin, which schemes and presets there are, and what the assets and files are called”, see the companion document **[SkinCustomizer-User-Guide-en.md](SkinCustomizer-User-Guide-en.md)** (7912 v1.5 Usage Guide—Skin and Skin Customizer); “companion document / usage guide” in the text refers to it.
> The data is only a reference to aid understanding: **the core is “why this is done”; values can be adjusted to suit your own skin, background and feel.**

---

## Design Orientation: Three Guiding Principles

Before going into the specific rules, let us first introduce the three overall design orientations of this skin:

1. **Ultimate practicality**—everything serves “playing / reading the chart / finding notes”; usability is never sacrificed for looks;
2. **Ultimate lightness**—as little decorative artwork and ornamentation as possible, saving rendering overhead and also avoiding interference with chart reading;
3. **As broad compatibility as possible**—a willingness to accommodate scenarios that other skins do not care to support, most notably **5:4 resolutions**, the narrowest common screen format: make it fit as well as possible so that even players using 5:4 can play smoothly without display bugs.

The layout geometry, H/L/T trade-offs, and colour and effect rules that follow all serve these three principles: any approach that is “pretty but blocks the field of view, eats performance, or can only cater to one kind of player” must give way.

---

## I. Design Specifications: Chart Reading, Colour Schemes and Interface (Core)

> **Several concepts introduced by this skin** (they will be used repeatedly below and are also the origin of several subheadings):
> - **Head–body colour separation**: an LN's head (H) and body (L) are separated in colour/brightness—**easy-to-read release notes** (LN players can ignore the body and follow only the heads);
> - **Tap–LN colour separation**: short notes (“rice”, Tap) and noodles (“noodle”, LN) are visually separated—**easy-to-read short LNs** (an LN so short that only its head remains will not be mistaken for a Tap);
> - **Per-lane colouring**: each lane uses a different colour—players can tell at a glance which lane a note is in;
> - **Fixed Lane**: the width of each lane is fixed, and the total width grows with the number of keys (For NEW players / For Mapper);
> - **Fixed Playfield**: the total width of the playfield is fixed, and each lane narrows as the number of keys increases (brick skin / ball skin);
> - **Hit bursts**: light effects that burst out on the judgement line at the instant of a hit (removed in this skin); **key-press lighting**: light above the judgement line when a key is pressed (retained in this skin).

This section is the genuine “design thinking” behind the whole design. The rules below were not made up on a whim; behind each one is a specific chart-reading scenario: in whatever situation players might misread, get distracted or miss a key, that is where we make a trade-off. The data is merely a reference for the current implementation; what we really want to convey is “why it is done this way”.

The overarching principle of the entire design can be summed up in one sentence: **do not compete with chart reading for attention—information that is needed should be clearly visible when needed, and when it is not needed it should quietly recede into the background.** The rules below are all concrete applications of this principle to individual elements.

### 1. LN bodies should be “slightly darker”

A long note (LN) consists of two parts: the head (H) and the body (L). When playing a long note, the part players actually use to read the rhythm—when to press down—is the head; the body only tells the player “hold this down, and for how long”. Therefore, the body and head must be visually layered:

- **The body must not be too bright**: if the body is as bright and eye-catching as the head, at a glance the player cannot tell which is the head and which is the body; the long note turns into “one bright bar”, making chart reading more tiring instead;
- **The body must not be too dark either**: if it is too dark, you cannot see clearly whether the long note is still there or how long it is, and it may even blur into the background;
- So the ideal state is “**slightly darker**”—you can see that it is a long note, but it does not jump out ahead of the head. In this way, during the duration of an LN, LN players can **ignore the body and follow only the head with their eyes**, which makes chart reading much easier.

Some people take it to an extreme: they make the LN body an extremely thin line (a style specifically for LN players). That approach is of course also valid, and it is indeed the least eye-catching; but for **ordinary, widely used LN presets (the wider ones)**, we likewise want to retain a certain degree of “head/body visual separation”—layering is not needed only for thin-line versions; wider versions need it too.

There are two ways to darken the body; choose according to the colour scheme and background:

1. **Lower the brightness**: make the body colour darker. Monochrome's **dark blue** body uses this approach: the head is light blue and the body is dark blue, separated by brightness alone;
2. **Increase transparency**: when the background is on the dark side, make the body slightly see-through; once the background shows through, the whole thing appears darker, and the translucent effect also looks more attractive and has more texture—so Pastel and Vivid chose **nearly white / pale pastel LN bodies at 50% opacity (alpha 128)** (the slot colours are not 100% solid white).

In one sentence: **“the body is darker than the head” is a hard rule; “lower the brightness” versus “make it translucent” is an aesthetic choice.** This practice of “separating head and body in brightness” can be called **head–body colour separation**—its purpose is precisely **easy-to-read release notes**.

### 2. The LN head (H) must do two things at once: head–body colour separation + Tap–LN colour separation

Many people treat the head merely as “the starting point of a long note”, but in fact it has to accomplish two kinds of distinction at the same time:

1. **Distinguish it from the LN body**: as stated in the previous point, the head must be brighter and clearer than the body;
2. **Distinguish it from short Tap notes**: this point is often overlooked, yet it is very prone to causing problems in actual play.

Why must the head look different from a Tap? Picture two scenarios:

- **Very short LNs**: some charts contain long notes with extremely short durations, so short that their actual length is even shorter than the head. At such times, the player **can see only an LN head; the body has not been drawn at all**. If the head looks exactly the same as a Tap, the player cannot tell whether it is an “LN head” or a “short note”.
- **Lazy finger lift**: some players cannot be bothered to lift their fingers when playing Taps. If they happen to encounter an LN head that looks exactly like a Tap, they will simply press straight down—and the result is **a green judgement (a bad early/late hit)** (they should have pressed an LN head, but instead receive a poor judgement of 200 or even 100).

So the head must be visually distinct from a Tap. **Pastel (per-lane colouring · pastel palette)** uses **transparency** to achieve this:

- Pastel's Taps have an opacity of **80% (that is, 20% transparency)**, making the visual weight of short notes a little weaker than that of the head: the head is solid and definite, while a Tap looks “a layer lighter”, so the two can be told apart at a glance;
- This also happens to solve a nuisance with **SV charts**: when the falling speed changes very slowly, Taps may stack on top of one another or partially overlap. If a Tap is an “opaque, neat rectangle”, once they overlap they directly merge into one long rectangular block, and the player has no way to tell how many notes are there; **80% opacity** makes overlapping areas accumulate colour, leaving the boundaries clear at a glance, so you can count exactly how many notes there are.

In **Vivid (per-lane colouring · vivid palette)**, the alpha of both Tap and H slots is **100% opaque**; it does not rely on Taps being paler for layering: Taps use bright white/cyan/yellow, H uses a slightly deeper shade of blue/gold, and the body's L slot is **50% opaque**. It mainly maintains separation through more vivid per-lane colours, head colour contrast and a translucent body.

In **Monochrome (monochrome palette)**, the colour budget is more generous, so there is no need to make Taps transparent: Taps remain **100% opaque** and use one colour; LN heads are uniformly **light blue**, and bodies use **dark blue (50% opaque)**. In this way, colour and brightness likewise achieve “head separated from body, head separated from Tap”—light-blue heads, dark-blue bodies and Taps in another colour are not confused with one another.

In one sentence: **“head separated from body, head separated from Tap” is a hard rule; among per-lane colouring schemes, Pastel uses 20% Tap transparency to reduce weight, Vivid uses vivid lane colours, H colour contrast and a translucent body while keeping both Tap and H at 100% opacity, and the monochrome scheme uses brightness and contrasting colours (Tap at 100%).** “Head/body separation” is **head–body colour separation** (easy-to-read release notes); “separation of short notes from noodles” is **Tap–LN colour separation** (easy-to-read short LNs).

### 3. Three palettes: Tap–LN colour separation vs per-lane colouring

First, an explanation of **per-lane colouring**: different lanes use different colours—for example, Note 1 is white, Note 2 is blue, Note S is yellow… Players can **tell at a glance which lane a note belongs to**. The corresponding three palettes are:

| Palette | Approach | How layering is achieved |
|---|---|---|
| **Monochrome (Tap–LN colour separation)** | Taps in all lanes use only **one colour**, and noodles (head/body) use **another colour** (light-blue head + dark-blue body) | Relies on **brightness + contrasting colour**: Taps are 100% opaque and can still be distinguished from the light-blue heads |
| **Pastel (per-lane colouring · pastel palette)** | **Each lane uses a different colour** (for example, Note 1 white, Note 2 blue, Note 3 yellow); Tap and noodles (head/body) use the corresponding pastel slots | Relies on **transparency**: Taps are 80% opaque (204/255, about 20% transparent), H is 100%, L is 50% |
| **Vivid (per-lane colouring · vivid palette)** | Per-lane colours are more vivid and higher in contrast; Taps are white/cyan/yellow, while H uses slightly darker blue/gold | Tap and H are both **100% opaque**, with layering achieved through lane hues and H colour contrast; L is **50% opaque** |

The two approaches look very different: per-lane colouring is visually more colourful and conspicuous, while monochrome is less eye-catching. **I personally prefer Tap–LN colour separation**, for a simple reason:

- Players who have been playing for a while and have already built a basic mapping **do not actually need colour to tell which lane a note is in**—when they see something falling down a lane, they naturally know which lane it belongs to;
- Per-lane colouring is basically meaningful only for **the most novice players who have not yet built that mapping**, helping them quickly become familiar with the lanes;
- By contrast, the monochrome scheme, because its colour choices are more generous (Taps can be 100% opaque without being confused with heads), is quieter overall and more pleasant to look at over time, and colour itself is less likely to interfere with chart reading.

So neither approach is absolutely superior: **beginners can choose per-lane colouring (tell lanes apart at a glance by colour); advanced/reading-focused players can choose Tap–LN colour separation (layering by brightness, calmer).** The three Palettes are divided along these lines: Monochrome is the monochrome blue family, Pastel is the softer pastel/white family, and Vivid is the more vivid version paired with o2jam animated LNs.

#### A detail: Why does Monochrome leave transparent gaps on the left and right of its notes?

**In Monochrome, the block-style Taps that were supposed to fill the lane are not drawn edge to edge in their textures.** Take `Tap- bold` / `Tap- light` as examples: the texture is 42 px wide, with 1 px fully transparent on each side; only the middle 40 px have colour (about 95%). After scaling to the lane width, a gap of about 5% opens between notes in adjacent lanes. The equivalent Taps in Pastel / Vivid, by contrast, **fill the full width with no transparent margins**: `Tap- bold` uses only a 2×1-pixel, full-width colour block that is stretched directly to the entire lane width at runtime; `Tap- light` also paints all 38 px of its width in full. Their adjacent-lane notes sit flush against each other and are separated by colour alone.

This follows from the difference between the two colouring approaches above:

- **Monochrome takes the “Tap–LN colour separation” route**: colour is mainly used to distinguish “rice” (Tap) from “noodle” (LN), and no longer to distinguish lanes—Taps in all lanes share the same colour, and heads and bodies likewise use the same set of colours. Since colour no longer says “which lane this is”, same-coloured notes in adjacent lanes must be separated by **shape or spacing**; otherwise, in dense sections, two same-coloured blocks in adjacent lanes sit close together and visually merge into one, making it harder to tell which lane they are in and how many notes there are.
- To leave gaps between lanes, the most direct method would originally be to adjust `ColumnSpacing`. But that would also cut open the **lane background panels**: strips of gaps would appear between panels, which looks unattractive and also breaks the continuity of the background.
- So Monochrome chose “**transparent padding inside the texture**”: without touching the geometry of the lanes and background panels, it simply insets the block texture by 1 px on each side (about 2.5% of the texture width per side), using transparent pixels to create the gap. Visually, there is thus space between lanes, while the background panels remain one continuous piece—that is where the roughly 5% transparent gap comes from.

**Pastel / Vivid take the “per-lane colouring” route**: the notes in each lane already use different colours, so when adjacent lanes touch, the change in colour already draws the boundary. Since colour has already done the job of separating lanes, there is no need for this extra gap; equivalent block Taps fill the lane directly, looking fuller and matching the lane width.

> Note: the “about 5%” here refers to **block-style Taps** that are meant to fill the lane (as well as block-family textures in Monochrome that reuse the same 42 px canvas with 1 px transparent margins on each side). In schemes such as `Tap- round` and `LN&Tap- circle`, which come with rounded or circular outlines, the transparent areas come from the shape itself; thin-line schemes such as `LN- line` and `LN- dash` also have their own independent width designs, and none of them is calculated according to this 5%.

### 4. Combo numbers: large font size + low opacity

Most skins draw Combo numbers very small and set their opacity to 100%. This approach has its rationale: small characters do not obscure the field of view. But it has two drawbacks:

1. The characters are too small and **not easy to make out**—you have to stare for a moment to confirm the combo count;
2. At 100% opacity, **no matter how small or thin they are, they still block a little of the view**, which is especially noticeable at high density.

We do the opposite: **make the characters larger and lower the opacity (the original textures are at about 20% opacity; the Customizer's Combo draft defaults to 25%)**. This is a deliberate trade-off:

- With large characters, players do not need to stare carefully during play; they can tell how high their combo is out of the corner of their eye;
- With low opacity, as the eyes scroll up and down following the falling notes, they naturally ignore the low-opacity digits and do not compete for attention; if players want to see clearly, they only need to **rest their eyes on them for a moment**, and they can read them;
- The result is: **it does not block the view, yet is clearer than “small text at 100%”**—I think it works better than the traditional approach.

Reference measurements: the main alpha of the Combo number textures is roughly 51–55, that is, **about 20% opacity**. When Customizer does not override the original images, the draft default is 25%; the original assets' roughly 20% is the design baseline—the two are not the same number.

### 5. Barlines: purple, thin, but definitely not 0

For the barline element, each of its three parameters has its own rationale:

- **The thickness must not be set to 0**: some charts come with barline effects; if the thickness is 0, the effects become completely invisible, which is a visual loss for players;
- **It must not be too conspicuous either**: bright green and red are both too eye-catching—red has a longer wavelength and more readily captures the player's visual field; so **purple, with the shortest wavelength**, was chosen. As a result, during ordinary play players do not really notice the barlines at all;
- **The thickness should be thin**: slightly thinner (osu defaults to 1.2; this skin measures `BarlineHeight: 1`). Normally it is almost invisible; but on charts with **dense barlines and effects**, thin lines become clearly visible through the “accumulation of quantity”, allowing the barline effects to be presented in full.

In one sentence: **barlines should be “invisible in ordinary play, appearing when there are effects”.** Reference colour: `255,0,255,192` (purple).

### 6. Score / ACC font: translucent, but not too faint

In Stable, the score and ACC in the top-right corner use the `score-*.png` font, and we have likewise lowered its opacity (reference measurements: about 80% opacity / 20% transparency).

The purpose is this: when the “percentage” is placed in the middle of the gameplay panel (the centred Score Percent version), it should not block too much of the player's view, so its opacity was lowered slightly; but it must not be made too faint either—then players would not be able to see their score clearly, and this font also has to appear on the **results screen**, where it still needs to be fairly prominent. Taking everything into account, a middle value was chosen: **semi-transparent, while retaining readability and prominence on the results screen.**

### 7. Key-press lighting is retained; hit bursts are removed

One of these two “effects” is kept and the other removed, for what is actually the same reason: **where the judgement line is, and what players use to judge whether they hit a note.**

**Why hit bursts are removed** (the “explosion / firework”-like light effect that bursts out on the judgement line after a note lands on it and is hit—controlled by `LightingN` / `LightingL`; this skin sets both images to 1×1 fully transparent, so there are no hit bursts):

- Our judgement line is not at the very bottom (480), but slightly below the middle of the screen (456)—for why the brick skin sets it at 456 rather than 480, see §II.2; for the reasoning behind the ball skin using 475 (originally 480), see §II.3. A note **disappears immediately** after being hit, so players do not need hit bursts to know they have hit it; if they miss, the note continues past the judgement line and downwards, and players naturally notice that too;
- At high density and fast flow, players can look at whether “most notes are above the judgement line, below it, or disappearing right around it” to judge whether they are hitting early or late—this is an important part of reading the chart. Hit bursts, by contrast, flash and block the line of sight, interfering with that judgement;
- So in this skin, hit bursts are **purely a negative optimisation** and are removed. This is also the standard approach of the vast majority of skins (though many minimalist skins remove “key-press lighting” along with them; we keep the latter).

**Why key-press lighting is retained** (the pale gradient above the judgement line that lights up with key presses; in the current version it is dynamically controlled by the stage lights `ColourLight#`):

- In some cases, players need to **tap the keyboard at random** to check whether their hands are positioned correctly. Without key-press lighting, they might not be able to tell;
- With it retained, they can tap around at random and find that all the lanes they are playing light up (for example, in 7K, they find all seven lanes lit), and know that their hands are positioned correctly; if they find they are mispositioned, they can quickly look down and adjust;
- However, key-press lighting **must not be set too bright**, or it will interfere with reading. The early baked version reduced the white gradient to about 20%; the current Customizer instead uses adjustable stage lighting, **50% by default**; if it feels distracting, you can lower its opacity under “Texture Adjustments → Stage Light” (0–100%, affecting only horizontal-line mode).

**Current specification (dev13):** The baseline image for key-press lighting uses the read-only, full-alpha `mania-stage-light-full.png` (a 161×193 white gradient). The software maps the RGB of the currently applied Tap palette by lane and writes it to `ColourLight#` in each `[Mania]` section, **with the fourth component fixed at 255**; the texture alpha of the managed `mania-stage-light-baked.png` then carries the actual transparency. Reason: osu! stable reads only RGB and ignores the fourth alpha component, whereas the lazer legacy decoder reads and applies the fourth component; if `RGB,128` were written, lazer would darken it a second time while stable stayed unchanged, making consistency impossible. The default target is **50%**; after horizontal-line baking the maximum alpha is 128; ring baking is fully transparent and effectively off, while the desired percentage is remembered so that switching back to horizontal lines restores it. When a new Tap palette is applied, colours synchronise automatically and are re-baked for the current mode. For old presets / O2jam without a NoteStudio applied record, colours are taken from the actual ColourLight; unapplied drafts are not read. The old baked asset `mania-stage-light.png` has a main alpha of about 52 (about 20%) and is kept only for historical comparison; `LightingL/LightingN` are still 1×1 fully transparent and do not participate in display.

> To avoid confusion: `mania-hit0/50/100/200/300.png` are **judgement effects** (patterns/text for judgement feedback; this skin keeps them, and they do have content when measured, with alpha ≈191; `mania-hit300g-0.png` is 1×1 transparent), not the “hit bursts” discussed here. The real hit bursts (hit lights) are `LightingN` / `LightingL`—in this skin they are 1×1 fully transparent → there are no hit bursts.

### 8. Condensed version: Remember this design in a few phrases

| Condensed phrase | Meaning |
|---|---|
| **Tap–LN colour separation, easy-to-read short LNs** | Short notes (“rice”, Tap) separated from noodles (“noodle”, LN) → an LN so short that only its head remains will not be treated as a Tap |
| **Head–body colour separation, easy-to-read release notes** | An LN's head separated from its body → LN players can ignore the body and read only the heads |
| **Per-lane colouring** | A different colour for each lane → see at a glance which lane a note is in |
| **Translucent Combo, deep-purple barlines — do not affect chart reading** | Large, faint characters and purple, thin barlines: they do not compete with chart reading |
| **Hit bursts ✗ / key-press lighting ✓ — player input at a glance** | No burst lights on hit; keep key-press lights, so even random tapping confirms hand position |
| **Fixed Lane / Fixed Playfield** | Two approaches to layout geometry (see §II) |

### 9. Trade-offs at a glance

| Element | Approach | What it is for |
|---|---|---|
| LN body | Darker than the head (lower brightness or 50% transparency) | LN players can ignore the body and read only the heads; head and body are distinguishable |
| LN head | Distinguished from the body + distinguished from Taps | When only the head of a short LN is visible, it is not confused with a Tap; avoids “a green judgement” from lazy finger lifts |
| Tap (Pastel) | 80% opaque (20% transparent) | Weaker than the head; lets you count notes when slow SV causes overlap |
| Tap / H (Vivid) | Both 100% opaque; Taps in bright per-lane colours, H one shade darker | Separated by lane colour and head colour contrast; L uses a 50% opaque body |
| Tap (Monochrome) | 100% opaque + a different colour | Colour layering still separates it under the monochrome scheme |
| Combo | Large font size + about 20% opacity | Does not block the view, yet makes the combo easy to read |
| Barlines | Purple, thin (≈1), non-zero | Invisible in ordinary play; presented in full on dense charts or charts with effects |
| Score/ACC font | Translucent (about 80% opaque) | The percentage in the middle-placement version does not block the view; it still stands out on the results screen |
| Hit bursts | Removed | Judgement line is in the lower-middle; notes vanish when hit; avoids interference with early/late judgement |
| Key-press lighting | Retained; stage light defaults to 50%, adjustable 0–100%, effective only in horizontal-line mode | Random tapping confirms hand position; can be dimmed to suit the background and how much distraction you can tolerate |

### 10. Current asset measurements (for comparison)

| Element | Asset (standard osu filename) | Measured value | Notes |
|---|---|---|---|
| Combo numbers | `combo-*.png` | Main alpha ≈51–55 (about **20% opacity**) | Large font size + low opacity |
| Score/ACC font | `score-*.png` | Main alpha ≈204 (about **80% opacity / 20% transparency**) |  |
| Key-press lighting | Current managed `mania-stage-light-baked.png`; read-only baseline `mania-stage-light-full.png`; legacy `mania-stage-light.png` | Baseline is a 161×193 full-alpha white gradient; `ColourLight#` holds per-column RGB with the fourth component fixed at 255; actual transparency is baked into the texture, default **50% → maximum alpha 128**; active for horizontal lines; ring mode is fully transparent and hidden, with the desired value remembered | The old baked asset has a main alpha ≈52 and is kept for historical reference only; stable ignores the fourth component, lazer reads it, so the fourth component cannot be used as a transparency switch |
| Hit bursts | `LightingN.png` / `LightingL.png` | 1×1 fully transparent | **No** hit bursts (the “blast/firework”-like light effects are not retained) |
| Judgement effects | `mania-hit0/50/100/200/300.png` | Have content, alpha ≈191; `mania-hit300g-0.png` is 1×1 transparent | Judgement feedback patterns, **retained** (they are not “hit bursts”) |
| Barlines | `skin.ini` | Colour `255,0,255,192` (purple); thickness `BarlineHeight: 1` (default 1.2, slightly thinner) |  |
| LN body | See the palette and LN scheme tables in SkinCustomizer-User-Guide-en.md | The L slots of all three built-in palettes are **50% opaque (alpha 128)**: Monochrome dark blue `#3f9eff`; Pastel / Vivid are nearly white or pale pastel (e.g. Vivid 1L `#f2f2f2`), not 100% solid white | For the design rationale see §I.1 and §I.2; Vivid's 100% refers to Tap/H, not L |

### 11. Lightweight: Why there is almost no beautification (and the “overall transparency” visual style)

Most skins put a great deal of effort into beautification (anime themes, elaborate backgrounds, animations, etc.); we did not go down that road, for two reasons:

1. **Pragmatism**: I do not have the graphic-design skills to produce a skin at that level;
2. **Performance**: excessive beautification places a fairly heavy overhead on low-end computers and may lower the frame rate—and **Stable's frame rate is tied to judgement**, so too low a frame rate may affect judgement.

So we tried to make a **lightweight skin that saves overhead**, while also being visually very **fresh and open**—on that idea, almost no anime-style beautification was done, leaving only a “transparent / minimalist” interface design. **Moreover, “overall transparency” itself is a major part of this skin's visual look**—so it is fair to say there is still some visual style to it:

- **Song selection screen: fully transparent**—as far as possible, let players see the chart's own background (background image), rather than have it covered by a layer of skin;
- **Mode selection screen** (the screen for choosing the **game format**: osu! / taiko / catch / mania): also follows the transparent route; only the medium-sized image in the catch (fruits) tab conceals a reference graphic—**Search Keywords (overview of search keywords)** and **Hot Keys (hotkey table)**—so players can consult them at any time; the tabs for the other formats are transparent / unobtrusive;
- **Mod selection screen** (the screen for choosing **play options** for the current chart, such as NoFail, HD, HR and so on): also as transparent as possible;
- **Results screen**: likewise as transparent / translucent as possible (for example, the results panel `Ranking-panel` is translucent, while `ranking-graph` is fully transparent); provided the results can be read clearly, it should obscure the background as little as possible;
- **Exception: `selection-tab` stays non-transparent**—if the row of Group / Sort tabs in the song selection screen (Recently Played / By Artist / By Difficulty / No Grouping) were also transparent, they would become “black background + pure black text” and be unreadable; so this small area keeps a non-transparent backing.

> ⚠️ A note on terminology: **Mode and Mod are not the same thing**—**Mode** is for choosing the game format (osu! / taiko / catch / mania); **Mod** is for choosing which options to enable when playing this chart (mods such as NoFail, HD, HR).

In one sentence: **strip away every decoration that can be stripped, so that everything left is “useful”; the performance saved is the headroom for judgement and feel. And “transparency” serves both lightweight design and this skin's overall visual style.**

---

## II. Layout Geometry: Fixed Lane vs Fixed Playfield

> Layout geometry determines “how wide the panel is, where it is placed, and how wide each lane is.” There are only two approaches: **Fixed Lane** (each lane has a fixed width, and the total width grows with the key count) and **Fixed Playfield** (the panel’s total width is fixed, and each lane narrows as the key count increases). Below, we first cover the shared coordinates and rationale, then the algorithms for each approach.

### 1. First, remember the two coordinate systems

- In `skin.ini`, `ColumnStart` / `ColumnWidth` / `Position` all use the **480-height coordinate system** (stage height 480);
- On-screen pixels = value × **1.6** (lazer’s `STABLE_MAGIC_SCALE_FACTOR`):
  - Column width `70` → **112 px** on screen; `74` → **118.4 px**; `33` → **52.8 px**; `57` → **91.2 px**.
- Therefore, the displayed size of every texture (H/L/T, tap) ultimately depends on the **column width in pixels**—change the column width, and every displayed size changes with it. But the specific rules fall into two types:
  - **H / T / tap** (elements rendered as a “single note texture”): **proportionally scaled** to the column width—the width is stretched to the column width in pixels, and the height changes by the same factor (see §III.1);
  - **L (LN body)**: does not follow proportional scaling—**in stable, a 1px-high L is “stretched/tiled only horizontally, with height unchanged”** (it remains a 1px-high color strip spread out across the hold’s length); **lazer’s L uses a different mechanism** (see §III.2 and §III.4).

Under 16:9, the stage width = 480 × 16/9 ≈ **853.33**; the golden-section point 61.8% of the way from right to left = 853.33 × (1−0.618) ≈ **326**.
(0.382 = 1 − 0.618: that is, the position 38.2% of the way from left to right, i.e. the golden-section axis at “61.8% from right to left”.)
→ The skin places the panel’s **horizontal center at x = 326**: `ColumnStart = 326 − total width / 2`.

### 2. Fixed Playfield (fixed stage / fixed panel)

**Design rationale: the panel’s total width forms a golden ratio with the “judgement line height,” and the panel as a whole is centered at x=326.**

| Item | Formula / Value |
|---|---|
| Total width (1–9K) | Panel total width 456 × 0.618 ≈ **281.8** |
| Total width (10–18K) | Double the panel total width = 2 × 281.8 ≈ **563.6** |
| Width per lane | Total width ÷ number of keys, rounded to an integer (more K → narrower lanes) |
| Start position | `ColumnStart = 326 − total width / 2` |
| 4K example | 70 wide × 4 = 280; start position 186 (326 − 140) |

- The judgement line uses **456** (bar/brick skins, HitPosition 456);
- Purpose: the panel as a whole sits on the 16:9 golden-section axis, with harmonious width-to-height proportions, so the “center of view” stays the same regardless of K;
- Applies to: Default - Bar, O2jam style, For Percy Players, For LN WALL player - Bar, etc. (all 4K configurations are 70 wide with start position 186);
- **Why is the judgement line for bar/brick skins 456, not 480?**
  - Players judge whether they hit early or late based on “whether the note disappears above or below the judgement line” (this is tied to the hit-effect trade-off in §I.7);
  - The notes in a bar/brick skin are very thin: if the hit position were placed at the very bottom, 480, a late note would fall below 480 before disappearing—but by then it would already be off-screen, so the player could not see at all that “it slipped down,” and the feedback that they “hit late” would be lost; the thinner the bar/brick skin, the more pronounced this problem becomes;
  - So bar/brick skins raise the judgement line a little: **456, approximately 95% of 480**—a carefully considered number that leaves enough margin for a late note to still be seen dropping below the line, without putting the judgement line so high that it squeezes the reading area.
- For why circle/ball skins can conversely use 475 (originally 480), see §II.3.

### 3. The 480-baseline version for circle/ball skins (judgement line 475)

Circle/ball skins place the judgement line at **475** (originally 480, the very bottom), while the total width is still calculated on the 480 baseline: ring mode needs to leave a little bottom-edge margin for the outer ring’s glow, so the line is moved up by 5 units.

| Item | Value |
|---|---|
| Total width (1–9K) | 480 × 0.618 ≈ **296.6** → 4K=74, 5K=59, 6K=49, 7K=42, 8K=37, 9K=33 |
| Total width (10–18K) | Double ≈ 590 → 59 / 54 / 49 / 46 / 42 / 40 / 37 / 35 / 33 |
| 4K example | 74 wide × 4 = 296; start position **178** (326 − 148) |

- Purpose: circular notes need a fuller stage, and the golden ratio is still maintained when the judgement line is pushed all the way down (475); the layout remains horizontally centered at 326.
- These are the column widths in the `Default - Circle` snapshot; applies to circle/ball-skin presets such as Default - Circle and For LN WALL player - Circle (4K: 74 wide / start position 178); the tap, H, and L of circle/ball skins come from the unified `LN&Tap- circle` package.
- **Why can circle/ball skins use 475 (originally 480), and why are they suited to a lower hit position?**
  - A circle/ball note is a very large round ball, but in the game program, **only the very bottom edge of the texture is the note’s true position**—that is, what is displayed visually is actually much higher than the “real position” (the ball’s visual center is right in the middle);
  - So even if the judgement line is placed all the way at the bottom, 475 (originally 480), players can still perceive it when the note drops down (the ball is still on screen); unlike bar/brick skins, it does not vanish as soon as it drops below 480;
  - Conversely, if a circle/ball skin raised its hit position, the ball’s large size and thickness would instead make the player’s view more restricted—so circle/ball skins suit a **lower** hit position (475).

### 4. Fixed Lane (fixed lanes)

**Design rationale: lane width stays constant, so the feel and reading width are consistent; the panel sits on the left, leaving space on the right; at 9K under 5:4, it extends exactly to the right edge of the screen.**

- Applies to: **For NEW players** (4K = 85 / 57).

| Item | Value |
|---|---|
| Start position | **85** for all key counts |
| Width per lane | **57** (57 for every key count) |
| 9K total width | 513 → right edge 85 + 513 = **598**, right up against the edge of the narrowest 5:4 screen, about 600 |
| 10–18K | Also 57 per lane (10K total width 570, 18K 1026); any overflow is left for osu to scale |

- **Why “9K + reserving 85 on the left”?**
  - At the narrowest 5:4 aspect ratio, the stage is 600 wide; **For Mapper**’s “18K all at 33” is too narrow for most players, so **For NEW players** focuses on **9K** (changing 18K to 9K leaves much more room);
  - Reserve **85** on the left (`ColumnStart = 85`): when players play Rank maps, the leaderboard on the left occupies about 85 pixels—reserving exactly those 85 lets the panel sit against the left side without being covered by the leaderboard;
  - Width conversion: `600 − 85 = 515` → per lane `515 ÷ 9 ≈ 57.2` → take **57** (9K total width 513, right edge 85+513=598, close to 600);
  - Why does **For Mapper**’s 18K version not set aside these 85 pixels? Because 18K is already cramped; giving up another 85 would make it too narrow.
- **What about 10–18K? Leave it to osu! to scale freely.** Under 5:4, most players will not choose 10K or above; if they insist on playing it, there is basically only one route: “scale Playground as a whole and reduce the lane width.” At wider resolutions (such as 16:9), this is not so cramped—so widescreen players still keep the original lane width and can enjoy wider lanes.
- Difference from Fixed Playfield: Fixed Playfield means “total width is fixed, and each lane narrows as K increases”; Fixed Lane means “each lane is fixed at 57, and total width grows with K.”

### 5. Special 10K 4+6K layout

- **10K 4+6K**: 10 lanes, each 100 wide, with **negative spacing** so the two sides overlap (two hand positions, 4 lanes + 6 lanes); `ColumnStart = 226`; this geometry is a special case, and subject to the underlying principle, the lane width in this layout has essentially reached the widest possible limit.

### 6. For Mapper (narrow lanes): design rationale and the narrowest 5:4 constraint

**Positioning**: a Fixed Lane option—narrow lanes for mappers to inspect charts and author maps (especially advantageous when authoring maps in Lazer; but even when using Stable to record beatmap previews, lowering the scroll speed a little makes the advantages very clear)—each lane is always **33** wide, the total width is `33K`, and the panel remains centered at 326 → `ColumnStart = 326 − 33K/2` (rounded). At 4K it is only 132 wide (52.8 px per lane on screen), so the displayed sizes of H/L/T also shrink to match 52.8.

**Why 33**: 5:4 is the narrowest common aspect ratio, so the available stage width = 480 × 5/4 = **600**. With `ColumnStart = 0`, the largest integer lane width that fits at 18K is ⌊600/18⌋ = **33** (34×18 = 612 > 600, which would be compressed). In other words, **For Mapper’s 33 per lane was designed for “18K at 5:4 resolution”**—so that mappers can inspect and work with 18K under 5:4 without compression.

But 33 is really too small for normal play, so a second fixed-lane-width option was designed—**For NEW players** (calculated for 9K and with the left 85 reserved; see §II.4).

**The two fixed-lane-width options are actually a pair:**
1. **For Mapper**: calculate the single-lane width for **18K under 5:4** (→ 33);
2. **For NEW players**: calculate the lane width for **9K under 5:4, then also set aside 85 on the left** (→ 57).

**Criterion for fitting under 5:4 without compression**: `ColumnStart ≤ 600 − total width` (right edge ≤ 600).

| K | Total width | ColumnStart | Right edge | Notes |
|---|---|---|---|---|
| 1–16 | 33K | 326 − 33K/2 (centered) | ≤ 590 | Centered and uncompressed; unchanged |
| 17 | 561 | **39** | 600 | Centering would give 607 (7 over) → switch to right-aligned |
| 18 | 594 | **6** | 600 | Centering would give 623 (23 over) → switch to right-aligned |

- Centered start positions for 1–16K: 310 / 293 / 277 / 260 / 244 / 227 / 211 / 194 / 178 / 161 / 145 / 128 / 112 / 95 / 79 / 62 (all right edges ≤ 590);
- Condition for staying centered without compression: `326 + 33K/2 ≤ 600` → `33K ≤ 548` → **K ≤ 16**; therefore 1–16K stay centered, and only those two settings change to **17K→39, 18K→6**;
- Another change would be to “shrink the column width and stay centered”: at 17K, 32 per lane → centered start 54, right edge 598; at 18K, 30 per lane → centered start 56, right edge 596—but this breaks the uniformity of “each lane stays at 33”; the “right-aligned” approach is currently used;
- Once 5:4 is satisfied, 4:3 (640), 16:10 (768), and 16:9 (853.3) all naturally need no compression;
- 33×18 = 594; when right-aligned, the right edge is 600, so the remaining difference of 6 falls on the left (left edge 0–6); if you want “ColumnStart = 0 and 18K exactly fills 600,” you need a fractional lane width of 33.33… (33.3333×18 ≈ 600), or simply leave a gap of 6.

### 7. Points to Note

- Changing `ColumnWidth` also changes the **displayed size of H / L / T / tap** (all are proportionally scaled with the column width in pixels)—do not think only in terms of the textures’ original px;
- The “panel center” must be **326**;
- For the configurations of the 9 bundled presets (8 common presets + `test` test control), see “Quick Reference for the 9 Bundled Default Presets” in SkinCustomizer-User-Guide-en.md and §II of this document.

---

## III. The H / L / T Trio and LN Approaches (Core Insights)

> **The conclusion first**: In lazer, a fairly reliable general approach is—**L at 1px high, H with a 1px-high original image, and T with a very wide, very flat transparent texture (for example, 256×1)**.
> The trade-off is that options with a taller H will have a gap of `Head/2` (the taller the head, the more visible the gap); in exchange, you get **no exposed tail and no black blocks**. Why this trade-off exists is explained below, starting from the most basic display rules.

> **First, get to know H / L / T**: A long bar is assembled from three textures in the skin—
> - **H** (head): the first piece you see when the long bar comes down;
> - **L** (body): the “body surface” strip shown for as long as it is held;
> - **T** (tail): the finishing texture at the end of the long bar.
> All the questions below about “why there is an extra piece / why a piece is missing” are the result of these three textures’ **displayed sizes** interacting with the game’s algorithm for drawing the body of a long note.

### 0. The big picture first: rendering-logic differences between stable and lazer (one table)

Let’s first condense what follows into one table—**the two game versions handle the same set of textures differently**:

| Element / Behavior | stable | lazer (legacy skins) |
|---|---|---|
| **tap, H, T** (single note texture) | Proportionally scaled to the column width (`scaled to fit columns`; `WidthForNoteHeightScale` can change the height) | Same: `LegacyNotePiece` scales proportionally (`Scale.X = Scale.Y = column width in pixels / texture display width`) |
| **L (LN body)** | **Stretched/tiled only horizontally to the hold’s length, with height unchanged** (1px high → a horizontally spread color strip; 32768 high → compressed/tiled to the hold length) | `LegacyBodyPiece`: `Scale.Y = max(1, 32800 / texture height)` → **a 1px-high L is vertically enlarged 32800 times**; at 32768 high, ≈1, normal |
| Body position / length | Body = the hold’s length: neither overshoots nor falls short | `body start = Head/2`, `body length = DrawLength − Head/2 + Tail/2` → **gap = (Head−Tail)/2, exposed tail = Tail/2** |
| `NoteBodyStyle: 0` (stretch branch) | — | **ineffective** in testing (withdrawn) |
| Result | 1px H + 1px L + 1×1 transparent T is clean and seamless on stable | A 1px L is enlarged → exposed tail is determined by **T’s displayed height** (T must be wide, flat, and transparent); the gap is determined by **H’s displayed height** |

In one sentence: **the only divergence is “how L (the body) is drawn”**—the proportional-scaling rules for tap / H / T are the same in both versions; stable tiles a 1px-high L into a strip, while lazer enlarges a 1px-high L vertically by a factor of 32800 and positions the body according to `Head/2` and `Tail/2` → which is what produces the whole chain of “exposed tail / gap / how much is missing” issues.
Below, §III.1 covers the proportional rules common to both versions; §III.2 explains why stable has no problem; starting with §III.3, we discuss lazer’s body.

### 1. Display rule: proportional scaling to the column width (single note textures such as H / T / tap; applies to both stable and lazer)

> This section is about **H, T, tap (and other elements rendered as “single note textures”)**—they are **proportionally scaled** in both stable and lazer.
> **L (the LN body) does not follow this rule**: in stable, a 1px-high L is “stretched/tiled only horizontally, with height unchanged” (§III.2); lazer’s L is handled separately by `LegacyBodyPiece` (§III.3, §III.4).

**First, a question**: How large does a texture actually appear in the game?

- Width: the game stretches (or compresses) it to the current “column width in pixels”—that is, `ColumnWidth × 1.6`. At 4K, common values are 112 px or 118.4 px; a narrow lane may be only 52.8 px.
- Height: this depends on whether the ini specifies `WidthForNoteHeightScale`. **Most skins (including this skin) do not specify this field**; when it is not specified, **both stable and lazer scale proportionally**—that is, the texture’s width is first stretched to the column width in pixels, and the height is then enlarged or reduced along with it according to the original image’s aspect ratio (**the same ratio on both axes**, rather than only stretching horizontally while leaving the height unchanged).

Written as equations:

```
Display width = column width in pixels
Display height = texture height × column width in pixels / texture width          (proportional)
```

**First, let’s clear up two common misunderstandings:**

1. **This rule is not exclusive to lazer.** stable’s wiki (osu!mania skinning) says that notes are “scaled to fit the individual columns”; if the columns in the same K have different widths, the narrowest column is scaled correctly, while the other columns are compressed to match its height. The `WidthForNoteHeightScale` parameter also originated in stable (back in the day, it was used for “thin notes”). lazer’s legacy skin uses `LegacyNotePiece` to implement the same logic. All columns in this skin are equally wide, so each column gets clean proportional scaling.
2. **“Stretch only horizontally; keep the height unchanged” refers to L (the LN body), not these note textures.** For H / T / tap, lazer scales **proportionally on both axes**—look at those two lines in lazer’s source code, `LegacyNotePiece.Update`:

   ```
   float noteHeight = widthForNoteHeightScale ?? DrawWidth;
   noteAnimation.Scale = Vector2.Divide(new Vector2(DrawWidth, noteHeight), texture.DisplayWidth);
   ```

   When `WidthForNoteHeightScale` is not specified, `noteHeight = DrawWidth`, so `Scale.X = DrawWidth / texture display width` and `Scale.Y = DrawWidth / texture display width`—both axes are multiplied by **the same ratio** (`texture.DisplayWidth` is the texture’s resulting display width after scaling, and `DrawWidth` is the on-screen width of this column). So a 42×10 texture in a 118.4-wide column displays as 118.4×28.2; if it were merely “widened horizontally with height unchanged,” it should be 118.4×10—which would be wrong.

**A concrete example**: a Tap texture 42 wide × 10 high in a column with a display width of 118.4—the width must stretch to 118.4, which is 118.4/42 ≈ 2.82 times the original; the height is also enlarged by the same factor, 2.82 times → 10 × 2.82 ≈ **28.2 px**. It is neither a 118.4 square nor the original image’s 10 px.

**What is exclusive to lazer?** This section (display rules) is shared by stable and lazer; the later “body gap / exposed tail” in §III.3, “1px L enlarged 32800 times” in §III.4, and the Tail conclusions in §III.5–§III.6 are specific to **lazer’s body rendering**—in stable, the body does not enlarge like this, nor does it end up with an extra or missing half-segment.

**What this means for texture authoring**: how tall a texture ultimately appears is **not determined by its “absolute pixels,” but by its “aspect ratio.”** For example, consider making a strip 1 pixel high: at 1 pixel wide it is a square and displays 112 high; at 256 wide it shrinks to 0.4 high. This is the foundation for all later discussion about “T needing to be wide and flat” and “a 1px-high L.”

(If the ini specifies `WidthForNoteHeightScale`: both stable and lazer switch to setting the height from this value—according to the wiki, this “makes the note’s height look as if its width were that value”; then it is no longer “proportional to the actual column width.” This skin does not specify it, so the discussion below assumes “proportional scaling.”)

### 2. Why stable’s old approach works

Many old skins use a very “clean” approach on **stable**: **H only 1 pixel high, L only 1 pixel high, and T a 1×1 fully transparent texture**.

Why does it have no problems in stable?

- **L**: When stable draws the long-note body, it takes the 1px-high solid-color texture and **stretches/tiles it only horizontally** (height remains 1px) to the hold’s length—it is just a strip of color, **will not be enlarged**, and does not extend beyond the hold; (H/T/tap are proportional per §III.1; L is a separate body render, which is precisely the greatest difference between stable and lazer)
- **H**: In stable, a 1px-high head is proportionally displayed as a very thin line, so there is no “overly long body/tail”;
- **T**: A fully transparent 1×1 texture—it does not display at all, so naturally there are no black blocks;
- Therefore, this set is both clean and seamless on stable.

**But as soon as you move it to lazer, problems appear**—it is not L’s fault; lazer handles 1px-high textures in a completely different way. The following three sections break it down step by step.

### 3. lazer's body layout: the formulas for gaps and tail overhang (most important)

First, let's see how lazer decides “how long to draw the body.” In lazer's `DrawableHoldNote`, the body's drawing range is calculated like this (`DrawHeight` = the displayed length of this hold, that is, the length to be drawn from the top of the hold to its bottom):

```
body start = Head.Height / 2
body length = DrawLength − Head.Height/2 + Tail.Height/2
```

**What are these formulas saying?** In plain language:

- The game does not intend to draw the body “exactly as long as the hold.” It deliberately starts the body **at half the head's height** (so the body can hide inside the head and join it more naturally, especially preventing a visible seam when the head has rounded corners); likewise, the body is drawn **half a tail height further down** at the end (extending beneath the tail texture so the tail and body join naturally).
- So the **top** of the body is recessed by `Head/2` from the top of the hold—but don't worry: this part is covered by the head texture and cannot be seen;
- The **bottom** of the body = start + length = `Head/2 + (DrawLength − Head/2 + Tail/2)` = **`DrawLength + Tail/2`**—**`Tail/2` beyond** the bottom of the hold.

To sort out what is “extra/missing” (`Head` = H's displayed height, `Tail` = T's displayed height):

```
Gap (body bottom does not reach hold bottom) = (Head − Tail) / 2
Tail overhang (body bottom extends past hold bottom) = Tail / 2
Gap + tail overhang = Head / 2        ← constant
```

**How should we read these two?**

- Where the body's bottom actually ends, and whether it is a “gap” or “tail overhang,” depends only on **the difference between H's displayed height and T's displayed height**: the more Head exceeds Tail, the shorter the body is (gap); the more Tail exceeds Head, the farther the body extends (tail overhang);
- If Head = Tail, then it is neither too long nor too short (gap 0, tail overhang 0)—but then tail overhang = Tail/2 = Head/2, so when Head is large, the exposed section can still be quite noticeable (this is the source of the “choose two of three” in §III.7 below);
- If Tail ≈ 0 (T is very flat), the gap ≈ Head/2—the body falls short by “half a head”;
- These two quantities **depend only on the displayed heights of H and T, and have nothing to do with scroll speed or how long this hold is in the beatmap**—so they are stable and calculable, not a random bug.

**Let's get a feel for it with a few sets of numbers** (Head/Tail are both displayed heights, in px; column width based on 112–118.4):

| Case | Head | Tail | Gap | Tail overhang |
|---|---|---|---|---|
| O2jam (column width approx. 112; H 256×1, T 256×1) | 0.44 | 0.44 | 0 | **0.22** (imperceptible) |
| For Mapper (column width 33→52.8; H 42×1, T 256×1) | 1.26 | 0.21 | 0.53 | 0.1 |
| test (Tap- bold's H, 2×1, displayed height approx. 59.2; T 256×1) | **59.2** | 0.46 | **≈29** (a visible “shortening”) | 0.23 |
| test + T 2×1 (same ratio as H) | 59.2 | 59.2 | 0 | **29.6** (tail overhang) |
| T uses a 112×112 black block (50% black) | any | 112 | small | 56 → half-hidden by the translucent black |

(The cases in the table with “taller H” are the gap described in §III.6; every row of this table will be summarized as “choose two of three” in §III.7.)

### 4. lazer's 1px L issue: it's not that “L is too short,” but that it is “magnified 32800 times”

So what on earth does that 1px-high L in lazer actually do? Look at one line in `LegacyBodyPiece` (the branch where `NoteBodyStyle` is not 0):

```
Scale.Y = max(1, 32800 / sprite.DrawHeight)
```

**What does this mean?** In plain language: lazer has a legacy hold rendering path for “non-0 `NoteBodyStyle`” (defaults 1 and 2): it wants to lay out the L texture using its original “raw pixel height” (using 32800 as the “reference height”):

- If L itself is very tall (**32768 or 32800** high): `32800 / 32768 ≈ 1` → Scale ≈ 1 → **no magnification**, and the body displays at its normal size;
- If L is only **1 pixel high**: `32800 / 1 = 32800` → **Scale = 32800 times**! The body is stretched vertically into an extremely long strip that fills the entire clipping region—and the excess spills out past the tail.

**This explains several things:**

- Why a 1px-high L “drags a tail/overflows” in lazer while a 32768-high L looks “normal”—it is not that L is too short; the 1px is magnified 32800 times;
- Why changing `NoteBodyStyle` to `0` (the stretch branch `Scale=(1,±1)`, no magnification) doesn't save it either—tested and ineffective, already reverted, don't count on it;
- Why even a 32768-high L is not completely problem-free: its `Scale≈1`, but that `+Tail/2` in §III.3 still exists—the body still extends half a Tail. It's just that the bottom of a 32768 texture usually has blank space/an end pattern, so only a tiny bit appears exposed (that “little bit inside the red frame”); stable does not have this problem (stable's body does not extend past the hold);
- The so-called “32768 visual shortening”: lazer compresses the texture to its calculated `body length` (which is `Tail/2` longer than stable's), so it is only “less shortened,” not a shortening bug;
- **Conclusion**: in lazer, a 1px-high L cannot be made normal via `NoteBodyStyle`; since the body fills the clipping boundary, **how much is exposed can only be determined by T's displayed height**—this is why the next section says “T must be wide and flat.”

### 5. Why T should use a “very wide, very flat” transparent texture

From §III.3 we already know: **tail overhang = Tail/2**, and `Tail` is exactly **T's displayed height**. By the proportional scaling rule in §III.1:

```
Tail = T texture height × column width in pixels / T texture width
```

When T's height is fixed at 1px: **the wider T is → the smaller its displayed height → the less tail overhang** (column width calculated as 118.4):

| T texture | Tail (displayed height) | Tail overhang = Tail/2 | Notes |
|---|---|---|---|
| 1×1 (square, old approach) | 118.4 | **59.2** | This is the source of “a big chunk of tail showing in lazer”; stable doesn't have this issue |
| 42×1 | 2.8 | 1.4 | Similar aspect ratio to a classic L |
| 64×1 | 1.85 | 0.93 | Still almost invisible |
| 128×1 | 0.93 | 0.46 | |
| **256×1 (recommended)** | **0.46** | **0.23** | Invisible to the naked eye → adopted |
| 2×1 | 59.2 | 29.6 | Used to compensate for the gap; but schemes with a small H “grow back” (see §III.7) |

**Key points from the table**:

- What determines tail overhang is not “how small T is,” but “T's aspect ratio.” **1×1 is a square** → displayed as 112×112 → Tail=112 → tail overhang 56, the largest tier;
- To minimize tail overhang, make T **wide and flat** (height 1px, width 256 or even larger) → displayed height approaches 0; transparent → not displayed, no black block;
- Why not use a black-block T: a black block (e.g. 112×112, 50% black) can indeed “cover” the tail overhang (translucent only hides half), but every hold ending gains an extra colored patch; a flat transparent strip is completely invisible. For why the black-block T was ultimately abandoned, see §III.10.

> ⚠️ Common misconception: “a 1×1 transparent T is the least conspicuous” → wrong. 1×1 is a square, displayed as 112×112, Tail=112, tail overhang 56. **You want flat, not small.**

### 6. Then what about the “gap”?—The gap is determined by H's height

Now it is the gap's turn: `gap = (Head − Tail)/2`. T can be very wide, making Tail approach 0—but **it bottoms out at 0**. Therefore:

```
Gap lower bound = Head / 2
```

**In other words, the gap is not something you can fully compensate by “adjusting T”**: no matter how wide T is, the gap can at best be reduced to Head/2; to make the gap smaller, the only option is to make **H's displayed height (Head) small**:

| H texture (example) | Head displayed height (4K 118.4 column width) | Gap lower bound |
|---|---|---|
| 256×1 (1px-high source image) | 0.46 | ≈0 |
| 42×1 (1px-high source image) | 2.8 | ≈1.4 |
| 42×10 (small square H) | 28.2 | ≈14 |
| 2×1 (taller H) | 59.2 | ≈29.6 |
| 210×190 (large-image H) | 101 | ≈50 |

- This is why schemes where H is also a 1px-high source image (256×1 or 42×1) look “just right”—Head is only a few tenths of a pixel to a few pixels, and the gap is at most 1–2 px;
- Whereas schemes with a taller H (such as 2×1 or a large-image H): Head is fifty or sixty or even over a hundred → gap Head/2 = thirty or fifty—this is the visually obvious “hold getting shorter”;
- If a tall H is replaced with a 1px-high one (or a wide, flat image) → Head becomes small → the gap disappears automatically (but the head becomes a thin line/small strip, so it looks different).

**At this point, all the formulas from §III.3 have been put into practice**: the body length is jointly determined by the displayed heights of H and T; T governs “whether the tail overhangs,” and H governs “whether there is a gap.” You cannot have both—unless you also make H small; this is the “choose two of three” in the next section.

### 7. Choose two of three: gap / tail overhang / black block

| Choice | Gap | Tail overhang | Black block | Representative / notes |
|---|---|---|---|---|
| **This skin's final approach** (T transparent, wide and flat) | Yes (= Head/2, only noticeable in schemes with a tall H) | No (≈0.2) | No | T 256×1 transparent; O2jam / For Mapper are almost perfect |
| T in the same ratio as H (T configured separately for each scheme) | No | Yes (= Head/2) | No | Every scheme is “long enough,” but tall-H schemes overhang by 30–50 px; tail overhang unacceptable → not adopted |
| T uses a black block (e.g. 112×112 at 50%) | Small | Covered (half-hidden by translucency) | Yes | A black/translucent block at the end of every LN; tried, works but not clean |
| H changed to 1px-high/wide-flat + T wide, flat, transparent | No (≈0) | No (≈0.2) | No | If you want “neither gap nor overhang,” this is the only way: make Head small; the cost is that the head becomes a thin line |

**Rule of thumb: T's displayed height should be ≈ H's displayed height** is “the condition for no gap”; but then tail overhang = Head/2.
**If you want tail overhang ≈ 0, make T very wide**; you cannot have both—unless you also make H small.

### 8. LN approach overview: two kinds of bodies—“throw-type skins” and “classic skins”

There are only three color schemes, but LN approaches can be made in many varieties, basically covering all the mainstream styles currently on the market. From the perspective of body height, they fall into two major categories:

**① 32768 ultra-long hold bodies (called “throw-type skins” by the community, English PERCY skin)**

- The player community calls this ultra-long body “**throw-type skin**” (short for “opportunistic skin,” English **PERCY skin**); it is called “opportunistic” because it can visually shorten the hold length noticeably—making holds look shorter than they actually are, thereby reducing reading pressure;
- Ultra-long schemes (32800 high; older docs also follow the community habit of calling them “32768 ultra-long”): the current built-in shape library includes `LN- square`, `LN- nail`, `LN- percy`, `LN- circle`, `LN- gradient`, as well as thin lines `LN- line` and `LN- dash`. `LN&Tap- circle` and `LN- o2jam` in old presets/compatibility assets are old combinations or dedicated art names, not individually selectable LN shape names in the new version;
- Most ultra-long schemes have no obvious separate head **H**; the currently selected Tap shape provides the head image. **PERCY** has an explicit “throw” amount: the current Note Studio default is **100 px**, adjustable in 1 px steps from **0–200 px** under “LN L display length settings,” affecting only the L of the `LN- percy` base type. Zero throw adds no extra throw, and the native Alpha dome starts sitting flush with the line at row 28; setting N shifts everything down by N rows: the default 100 corresponds to first visible row 128, and the maximum 200 corresponds to 228. The other shapes each have a fixed top reference that does not vary with width (historical derivation in §III.9).

**② 1-pixel-high classic schemes (LN- classic / O2jam)**

- Both the head and body are only **1 pixel** high, appearing as a short strip; many skins use this classic hold approach, such as the skins of 0133 and 5193;
- See §III.10 for the trade-offs among its head/body/tail textures.

(For which approach names use which kind of body and which preset they correspond to, see the LN approach table and the quick reference for the 9 presets in SkinCustomizer-User-Guide-en.md; for the differences between the new shape library and old preset combinations, see “Shape specifications and schemes” in that document.)

### 9. 32768 ultra-long schemes: based on the “square family,” precisely designing head/tail tiling for the “widest lane width”

- **First distinguish the historical calibration from the current generation specifications.** Early ultra-long throw-type skins used the old `LN- square` (old asset about 32 px wide × 32800 high, with a transparent tail once reserved at the top end) as the base for deriving head/tail tiling; the current Note Studio has switched to a rebuilt shape library: **the visible width is 95% of the lane width** (on a 128 canvas, a solid-color rectangle 122 px wide, visible from row 28 onward; the old 32 width has been updated). Writing to disk is now uniformly on a **128×32800** canvas: `gradient` is a native vertical Alpha gradient (tail tip at row 32, peak at row 197), `nail` is a rebuilt anti-aliased cone (from row 28), `circle` is a rebuilt semicircular cap (from row 52), `line` is a rebuilt thin round cap (from row 27), `dash` is rebuilt round dots (from row 24), and `percy` is a proportionally scaled native Alpha dome. Width only changes the cap radius, cone height, or dot diameter; each shape's top reference does not drift with width, so the old calibration derivation below only explains “why calibrate to the widest lane,” and no longer describes current generation results; Percy's throw is independent and purely additive over 0–200 (default 100: zero throw first row 28, default 128, maximum 228).
- The following is the design rationale for the early schemes calibrated to the **widest version of the lane** (ball-skin 480 scheme: 4K 74 wide = 118.4 px displayed):
  - Even in the widest-lane scheme, the skin's hold tail does not spill past the next hold's head; instead it meets the next hold's head **exactly**—achieving precise tiling;
  - With any scheme whose lane width is slightly smaller (For NEW players 57, Bar family 70, For Mapper 33…), the hold retracts a little and leaves some space—the actual visual effect is that it “throws” a little, but the degree of “throw” is not high, so it doesn't matter;
  - The overarching principle in actual use: **rather let it be slightly too short than let it become too long and overflow.**
- The other 32768 schemes (`LN- nail`, the ball-skin body of `LN&Tap- circle`, the solid thin line `LN- line`, the dotted white thin line `LN- dash`…) **are all precisely fine-tuned from this base**: their tails are guaranteed to meet the next hold's head exactly at the widest lane width—neither overshooting nor falling short.
- The ini editor opened later allows players to set the column width freely; if a player sets a lane width wider than the widest preset, that is no longer something the author should be expected to account for.

### 10. Classic schemes: why the final choice is “1px H/L + transparent 1px T” rather than a black-block T

- Classic hold skins (such as the `LN- classic` and `O2jam` schemes) are characterized by **both the hold head and body being only 1 pixel high** (appearing as a short strip); many skins use this classic hold approach (e.g. the skins of 0133 and 5193);
- However, **most classic skin schemes add a pure black block as the T texture (the hold-tail texture) at the tail of the hold**. The reason is that they do not set the heights of H and L to 1 pixel—when pixels are too tall, stable osu! lets the hold tail overflow during tiling (displaying longer than it actually is, spilling behind the next hold's head); in that case a pure black block T texture is necessary to cover the excess;
- The author also briefly tried this “black-block T” scheme earlier while **adapting for lazer** (T as 112×112, 50% black, etc.), but it comes at a cost:
  - If the player has not set the gameplay interface opacity to 100% pure black, and this skin's gameplay panel is not opaque pure black either, then the pure black block will be visible to the player and hurt the visual experience;
  - For the pure black block not to affect the look, the gameplay panel background would have to be solid black, with not a trace of transparency;
- But the author wants this skin to be as practical as possible without sacrificing viewable information: so **key effects, measure lines, and the gameplay panel** are all retained; **the reason the gameplay panel has a little transparency is precisely to let players see the background image behind it**; if made solid black, the background image would be harshly cut off—poor visual effect for players who want the whole gameplay interface to feel cohesive;
- Therefore, since the gameplay panel cannot be solid black, the black-block T scheme cannot be used; the current scheme was adopted instead: **both H and L use 1-pixel-high textures, and T uses a transparent 1-pixel-high texture (e.g. 256×1 fully transparent)**;
  - This achieves precise head/tail tiling between holds (although they may overlap by less than 1 pixel, that is completely imperceptible in-game),
  - and also removes the black block from the T texture, making the overall look more natural.

---

## IV. Quick reference for common phenomena (general)

| Phenomenon | Real cause | Conclusion / workaround |
|---|---|---|
| 1px-high L trails and overlaps in lazer | `LegacyBodyPiece`: 1px height is magnified by `Max(1, 32800/DrawHeight)` ×32800 | 1px L must be paired with a short Tail; don't count on `NoteBodyStyle: 0` (tested ineffective) |
| 32768-high L also overhangs a little | The body always extends an extra `Tail/2`; when T is 1×1 this = 56 | At 32768 it only looks slight because of blank space at the bottom of the texture; switching to a flat T reduces it to 0.2 |
| “32768 visual shortening” | lazer compresses the texture to `body length` (Tail/2 longer than stable's) | Normal behavior, not a bug |
| A 1×1 transparent T instead exposes a lot | 1×1 is displayed as 112×112 → Tail=112 → overhang 56 | **T must be wide and flat** (256×1), not small |
| After switching to a 2×1 T, O2jam “grows back” | O2jam's H has a displayed height of only 0.44, and Tail 56 is far greater than Head | T's displayed height must follow that scheme's H; a global T can only be a compromise (256×1) |
| Presets like `test` have L shortened by ~30px | H is Tap- bold (2×1→59.2 high), gap = Head/2 | Accept it (wide, flat T); or change H to a 1px-high/wide-flat image; or make T the same ratio (but tail overhang results) |
| Black block hides the tail | An opaque/translucent T covers the tail overhang | Works, but adds an extra colored block at every tail; 50% black only hides half |
| Deleted scheme still shows in lazer | lazer uses the copy from import time and does not read skins | Delete the lazer entry → re-import the new `.osk` |

---

## V. Quick reference for values (general formulas + 4K examples)

- Column width: `ColumnWidth` × 1.6 = screen pixels. Example: `70` (Bar/Playfield) → **112 px**; `74` (Circle/480-based) → **118.4 px**; `33` (For Mapper) → **52.8 px**; `57` (Fixed Lane) → **91.2 px**.
- Displayed height = texture height × column width in pixels / texture width.
- `Head` = H displayed height; `Tail` = T displayed height; `gap = (Head−Tail)/2`; `tail overhang = Tail/2`; `gap+tail overhang = Head/2`.
- Common Head values (at 112 column width): H 256×1 → 0.44; H 42×1 → 2.7 (at 52.8 column width it is 1.26); H 42×10 → 28.2; H 2×1 → 59.2; H 210×190 → 101.
- T (1px high) displayed height (at 118.4 column width): width 1024→0.12, 512→0.23, **256→0.46**, 128→0.93, 64→1.85, 42→2.8, 32→3.7, 16→7.4, 8→14.8, 4→29.6, 2→59.2, 1→118.4.
- **dev6 historical final specification (old-version record only; does not equal the full output of current dev9):** L 1px high (classic 42×1; o2jam animation 256×1×12 frames) + H 1px-high source images (O2jam 256×1, For Mapper/LN- classic 42×1, Tap- light 42×10) + T 256×1 fully transparent (shared by all schemes in the old version); the old version accepted the `Head/2` gap of tall-H schemes (Tap- bold / circle etc.), with no tail overhang and no black block. Current Note Studio's on-screen generated images uniformly use a 128×32800 canvas and their respective visible widths; for ultra-long shapes, please refer to the SkinCustomizer-User-Guide-en.md specification table and source code.

---

> This article is a design experience post centered on the **7912 v1.5 skin**: scheme names/preset names in the text (For Mapper, For NEW players, LN- square, etc.) all use this skin as an example; for this skin's gameplay, instructions for the three tiers of use, quick reference for schemes/presets, and asset naming, see the companion document **[SkinCustomizer-User-Guide-en.md](SkinCustomizer-User-Guide-en.md)**.
> Synchronization notes (current): taking post-dev9 real-world measurements as the starting point, the current design still maintains 9 presets with color schemes separated from shapes; Vivid Tap/H 100%, the original default Pastel (now renamed Nascent) Tap 80%, and all three L 50% variants remain in use. The alpha descriptions of the original assets in the experience post serve only as design rationale: the Customizer's Combo draft defaults to 25% and Hit to 75% (maximum alpha about 191, preserving the original artwork's appearance). For the final stage-light rules see §I.7: stable reads only the RGB of `ColourLight#`, while lazer also reads the fourth item, so the fourth item of all Mania sections is uniformly 255, and actual transparency is baked only into `mania-stage-light-baked.png`; 128 in old preset snapshots has been migrated to 255, and Pillow no longer multiplies alpha a second time. LN generation uses a uniform 128×32800 canvas: square is a rebuilt solid-color rectangle, circle/line are rebuilt anti-aliased semicircular caps, nail is a rebuilt cone, dash is rebuilt uniform round dots, gradient uses a native Alpha gradient, and Percy retains the native Alpha dome with proportional scaling; each shape becomes visible starting from its calibrated top reference (square 28, gradient tail tip 32, nail 28, circle 52, line 27, dash 24). Percy's throw is purely additive, default 100 px, adjustable 0–200: zero throw first row 28, default 100 corresponds to 128, maximum 200 to 228. The old 237 canvas, dev6/32 width, etc. are retained only as historical derivations and are no longer current specifications.
>
> **The following are historical tool synchronization notes from the dev9/dev10 stage; where they conflict with current dev13 behavior, the following paragraph prevails.** > Tool synchronization: each preset can now be exported individually as a `.osk` from the “Presets” page (essentially a skin ZIP that can be shared directly with players; the name inside the package is written as `7912 v1.5 · preset name`, and it contains only the finished skin, without the customizer/backups/preset library, and does not depend on the local `Assets` path); when designing, remember that `.osk` contains “the finished product after applying at that time,” not a preset project that can be edited further. The “Sounds…” button at the bottom right of the window can replace standard/soft/drum hitsounds (WAV/OGG/MP3 files are copied as-is, without transcoding), with the original files on first replacement kept in `Custom/orig/hitsounds/`; the “Operation Log” now keeps snapshots from before the most recent 30 changes and can return to any step; a restore action itself also occupies a new step, so multi-step undo and redo are possible. Color/shape drafts in the preview are still not written to disk and are strictly separated from these formal operations. The Operation Log page also includes a built-in read-only “Skin Checkup” that can export missing assets, version and environment information, abnormal tracebacks, etc. as a sanitized JSON; when reporting layout/corruption issues this is easier to pinpoint than a screenshot, and it does not modify the skin. When switching the base type of a custom LN shape, the widths of all three lanes take the new base type's native values: `LN- line` / `LN- dash` are thin bars of about 14.06% / 13.28%, and cannot reuse the roughly 94% width of the solid `LN- circle`; otherwise the original 18/17 px thin-line master would be stretched laterally to several times its thickness; the width can still be adjusted separately afterward, and a saved shape also uses the adjusted draft width. For small screens/scaled use, the main window has a minimum size of 1024×680; the settings window's content area scrolls vertically with “Close” fixed at the bottom, and the sound and preset editor windows also have minimum sizes, so action buttons will not be clipped by shrinking a window. Scrollbars are now shown or hidden by the same mechanism based on whether the live content overflows; color schemes/shapes are edited, renamed, and deleted via right-click; built-in mask shapes do not show Edit, while geometric shapes you saved yourself can be updated in place; color-scheme outline width has a 0–45% slider, H/S/L have short sliders (H with a hue spectrum), and the Percy length slider also supports fine adjustment with the arrow keys after clicking it. Normal previews no longer repeatedly display the redundant notice “preview only, not written to disk.” **dev10 subsequent completion:** The color rows for Combo and Hit also now have the full set of short sliders for H spectrum, S 0–100%, and L 0–100%, and the four color-scheme groups (Note main body/outline/Combo/Hit) uniformly support arrow-key fine adjustment after clicking; 4K per-lane coloring defaults to osu's inner/outer split 1-2-2-1, and can be switched to a left/right split 1-1-2-2 with one click via the `4K lane split: … ⇄` button in the “Preset Note Scheme → ① Color Scheme” tool row. Switching synchronizes the 4K Note/H/L/T, KeyImage, Colour, and ColourLight; other key counts remain unchanged; subsequent application of color schemes/shapes/stage lighting and previews all follow the current mode in skin.ini, with no hidden state needed. **dev10 audio synchronization:** Windows' built-in MCI support for decoding OGG is unreliable, so auditioning cannot assume the system has the corresponding codecs installed; dev10 changed OGG/MP3 auditioning to the lightweight miniaudio library bundled with the program (in-memory decoding to PCM → WASAPI playback), while WAV still uses winsound, and actual playback and stopping were tested in the frozen EXE. Auditioning only decodes for output; it does not transcode or modify skin files; formally converting sound effects is a separate step. The only `normal-hitnormal.wav` originally in the bundled skin has been encoded as `normal-hitnormal.ogg` (retaining 48 kHz stereo and a duration of about 0.1638 seconds, libvorbis q6, about 9 KB), and now all 12 standard hitsounds are OGG; the converted `normal-hitnormal.ogg` is directly designated the **original factory sound effect** and no longer shows “Replaced,” and `Custom/orig/hitsounds/` also has the fixed archive of the old WAV generated by this conversion cleared out, to avoid “restore original” falling back to WAV again; the pre-conversion state can still be recovered from backup history. This version's Git codename is `v1.5_dev10`; the official v1.5 release has not yet been finalized. **On-device correction record:** The earlier conclusion that “transparency is also adjusted through the ini” was wrong; actual osu! stable frames show that the four columns of lights remain lit at alpha=0, and the official wiki also lists `ColourLight#` as RGB. The software now writes RGB+255 and actually scales alpha on the managed StageLight texture (the ring is all zeros); the reason the ring image sat too high was that the generator failed to convert the entire HitPosition line containing a `//` comment to float and fell back to 402; it is now generated using the real value 475, and on a 74-wide canvas it is 237×258, leaving only normal small padding at the bottom. The on-device screenshots came from the player manually entering a replay; CUA can launch and screenshot osu, but local permissions do not allow system-level keyboard and mouse input, window-level input cannot drive the native game, and a self-drawn preview cannot be passed off as in-game acceptance. **Preview architecture synchronization:** After the user pointed out that each page's local preview maintained its own key count/ratio and that the interaction flow was fragmented, dev10 finally merged the original self-drawn canvases of the Note scheme and INI editor into a persistent preview column on the right, outside the primary tabs; only one set of controls remains for key count from 1–18K and aspect ratio, and the display switches by source among Note candidates/nine-grid drafts/Note drafts embedded in Tweaks, unapplied INI parameters, and the actually applied skin on other pages. The self-drawn `client=stable/lazer` only stores a label and does not change behavior; this fake dropdown at the top of the INI editor has been removed; the persistent preview is still not equivalent to real osu rendering, and small unapplied drafts such as Combo/Hit remain in their respective thumbnail previews, and the global preview refreshes after formal application.


> **Supplement on how to use the current development version (1.5.0b2.dev2) program:** ① The five primary pages share a large preview on the right, with key count/aspect ratio unified at the top of the preview bar. Clicking a preset performs a virtual overlay according to saved categories: Notes mapping, INI layout and colors, percentages, stage-light RGB, and the saved 50% transparency are all reflected in the preview; other unsaved categories keep their actual baseline and are restored when switching pages. The preview is a Pillow approximation and does not replace on-device screenshots. ② In `Texture Adjustments`, the Combo draft only redraws the number layer, and Hit only redraws the selected hit graphic; the first entry still draws everything in full. Combo defaults to white/25%/100%; the H field is an angle from 0–360°, while S/L are percentages. ③ At the top of the `.ini editor`, you can fuzzy-search by the original English names (ignoring spaces, underscores, and hyphens, with colour/color normalized interchangeably); Enter selects the first item and Esc clears the search; the full help is shown below, and the notes column on the right is only for the user's own end-of-line comments. ④ Only shapes need a built-in distinction: bundled alpha masks cannot be edited geometrically, while custom/imported shapes use editable geometry recipes. Every palette — currently the default records are named Monochrome / Nascent / Vivid, with the original default `Pastel` renamed to `Nascent` — is the same kind of ordinary editable record. Right-click Edit followed by Save updates that original record, keeping its ID and current name. Rename saves the new name directly: for example, after the default `Pastel` is renamed to `Nascent`, **`Nascent` is its new name, not a temporary display alias**; its stable ID remains `pastel`, so existing references still find it, and related internal scheme labels update too. Deleting a palette removes that record. Every shape can be renamed or deleted; built-in shapes do not offer geometric editing, and renaming saves a new name while their underlying mask and stable ID stay unchanged. Special schemes are ready-made fixed artwork: O2jam and imported schemes share one library and offer no editing, only rename/delete, with already applied rendered images preserved. The player handles references broken by deletion; Pastel in the design notes still refers to the original standard palette, which is now named `Nascent` in the current palette library. ⑤ Stage-light colour automatically follows the applied Tap palette or fixed special scheme; fixed schemes use the alpha-weighted mean colour of visible pixels in their actual rendered Tap textures, and opening Texture tweaks automatically corrects stale ini colours left by older versions. Stable/lazer consistency is achieved with `RGB,255` + baked textures; opacity is adjusted only in “Texture Adjustments → Stage Lights,” and the fourth item is not changed in the INI. ⑥ After applying or reloading a preset, the PhotoImage still held by the shared canvas is retained, and the current preview is actively refreshed, so dragging the window to restore it is no longer necessary. ⑦ In Custom Note schemes, Note body, opacity, outline colour and outline width apply only to the selected material cell; outlines are stored and rendered independently for each Tap/H slot, legacy shared-outline palettes remain compatible, and LN bodies L are still not outlined. Hit defaults to white / 75% maximum opacity / 100% scale. ⑧ In the right preview, middle transparent-bar mode uses the same stable positioning constants as the generator (0.576 accuracy scale, right margin 10), so the sample 97.80 digits centre on the target playfield axis; the visible % icon keeps the ordinary right-aligned HUD placement.
