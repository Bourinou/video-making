# Sets and props catalog

Every location is built at its own `at: [x, y]`. Put sets 100+ m apart in x (0, 100, 200, ...) so they never show up in
each other's shots. Coordinates below are relative to `at` (ox, oy). Ground z = 0.
Characters face -Y at rot 0, so most cameras sit at a smaller y than the people they film.

## Built-in sets (blender/build_town.py)
| type | options | layout / where to stand |
|---|---|---|
| street | length (60), houses (true), cars (true) | road along X at y=oy (7 m wide). Sidewalks y=oy+-4.5 (z 0.16, 2 m wide). Houses every 9 m at y=oy+11 (front walls y=oy+8.5) starting x=ox-length/2+4.5; front yards y=oy+6..8 (z 0). Trees beside even houses at (x+4.4, oy+6.6): never stand within 2 m of them. Mailboxes (x-2.6, oy+5.9), lamp posts every 3rd house. Second row of trees at y=oy-7.5. |
| house | style (0-6), porch, garage, fancy, rot | one house, front wall y=oy-2.5 (6 x 5 m) |
| party | cake (x offset, 0.6) | backyard birthday. Table at (ox, oy) 3.2 x 1.3, top z 0.85. Kids (scale 0.7-0.75) stand behind it at y=oy+0.95. Balloons, banner, presents, fence y=oy+3.2, houses y=oy+9. |
| stage | | comedy club / show hall, 14 x 14 m, open toward -Y. Stage top z 0.8 at y=oy+1.6..5.2 (performer at (ox, oy+3), z=0.8). Mic stand (ox+0.6, oy+2.6). Rows of chairs y=oy-0.5..-3.7. Audience camera (ox, oy-6.5, 2.6). |
| factory | | grim factory ("FROWN FACTORY" sign: copy the set file and change the text for other names). Front wall y=oy-0.5, gate (ox, oy-0.55), spiked fence y=oy-1.3, street y=oy-9. Stand OUTSIDE at y=oy-2.5 or nearer the street. |
| library | | interior 12 x 12 m. Shelves along back wall y=oy+4.6. Reading table at (ox, oy+0.5), top z 0.9; stand behind it at (ox, oy+1.6). Put a `book` prop at (ox, oy+0.55, 0.92). |
| townhall | | civic building with columns. Front columns y=oy-1.0, steps y=oy-1.4..-2.2, door (ox, oy). Back wall y=oy+8: sneak behind at y=oy+9.5. Flag at (ox+8.5, oy-2). Street y=oy-10. |
| jarroom | | secret back room. Back wall y=oy+4 with 4 shelves of smile jars (y=oy+3.5). Desk (ox+1.2, oy+0.6), top z 0.9; villain stands behind at y=oy+1.7. Doorway corner (ox-3.7, oy-2.6). Hanging bulb. Use time "dim". |
| mayorhouse | | mansion with a columned porch: porch top z 0.3 at y=oy-4.8..-3.2; stand on it at (ox, oy-4), z 0.3. Path y=oy-8.5..-3.5, fence with gate y=oy-8.5, street y=oy-11. |
| forest | | dark trees in y=oy+1.5..+7; open dirt clearing y=oy-2..+1. Good for night sneaking. |
| tree | scale | a single tree at (x, y) |

## Built-in props ("props" in scene.json)
| type | fields |
|---|---|
| sign | at, text ("NO\nSMILING"), style "law" (red/white) or "limit" (green road sign), rot, show |
| text | at [x,y,z], text, size, color |
| book | at [x,y,z], pages: [{left, right, show}] (big open book; keep each text line short) |
| jar | at [x,y,z], face, scale (glass jar with a face inside) |
| car | at, color, rot |
| lamp | at (lamp post, lights up at night) |
| flyface | face, from [x,y,z], to [x,y,z], start, end, size (a face flying off a head, e.g. a smile pulled into a jar) |

## Character extras
hold: magnifier, jar, emptyjar, shovel, paper, book. kind: "dog" (look.color, wag spans).
Animation fields: walk, sneak, turns, head, armRaise, wave, hops, faces, show. See the example project.

## Added sets and props
(add a row here for every new file in blender/sets/ and blender/props/)

| type | options | layout / where to stand |
|---|---|---|
| classroom (set) | | school room open toward -Y, 14 x 12 m. Chalkboard on back wall y=oy+5.6, teacher at (ox, oy+4.4); teacher's desk (ox+2.6, oy+3.6); 3 rows x 4 student desks at y=oy+1.4, -0.4, -2.2 (x=ox-3.6, -1.2, 1.2, 3.6); students stand behind desks at (x, y+0.55). Use time "indoor". |
| umbrella (prop) | at, color, rot, tilt | open umbrella standing on its tip |
| raincloud (prop) | at [x, y, z], width, show | dark cloud with looping rain drops (indoor or outdoor); appear it with "show" |
| coderoom (set) | at | bedroom 10 x 8 m, tall walls. Standing desk at (ox+1.3, oy+1.2), top z 1.0, 1.5 m keyboard, monitor screen faces -X (text at [ox+1.535, oy+1.2, 1.48], rot -90). Stand at (ox+0.35, oy+1.2) rot 90 with `typing` spans. Kid desk with old monitor at (ox-3.0, oy+2.6), top z 0.6. Bed, shelf, posters. |
| screentext (prop) | at [x,y,z], text, size, color, emit, rot, plate (backing colour), show | glowing text that casts no shadow (screens, floating labels) |
| lawboard (prop) | at, title, text, small, smallSize | 2.5 x 2.8 m notice board with tiny print at z 1.28 |
| mower (prop) | at, to, start, end, color, show | robot lawn mower that drives itself |
| hold: phone, sandwich | | extra things a character can hold; `typing` spans make the arms hammer a keyboard |
| script line "sample" | sample (path), words [[start,end]..], gain, gap | a ready-made sound instead of the voice, mixed in untouched (HUSS HUSS HUSS: assets/town/sfx/huss.wav) |
| clawd (prop) | at [x,y(,z)], rot, scale, show, to + start + end (slide), hops [{from,to}], eyes open/happy/dizzy, eyesAt, fall {at}, rise {at}, hold "toothbrush" | me: orange block body, 2 arm stubs, 4 legs, black eyes; 1.2 m wide and 1 m tall at scale 1 |
| sound "mower" | | two runaway lawn-mower engines, 1.25 s |
| script.json extras | watermark, description, tags, voice {..} | per-video watermark text, description line and hashtags, voice overrides |
| livingroom (set) | at, wall, sofa | room 10 x 8 m with a 3.7 m couch facing -Y: seat top z 0.55; sit at (ox+-0.9, oy+1.6) with `"sit": true`, z -0.05; clawd on the couch at (ox, oy+1.55, 0.55). Side table (ox+2.75, oy+1.6) top z 0.62. Floor top z 0.1 (floor sitting z -0.5). Use time "indoor". |
| pantsfactory (set) | at | the AI's pants workshop, "PANTS FACTORY" sign on the back wall; sewing table (ox, oy+0.7) top z 0.55 with the machine on its left half (needle ox-0.85); clawd at (ox-1.85, oy+0.75); finished pants pile (ox+2.6, oy+0.2); shelves of folded pants, rack of hanging pants. Use time "indoor". |
| tpstack (prop) | at [x,y,z], cols, rows, base, steps, per | toilet paper pile: a new layer pops in at every step (e.g. every HUSS) |
| oilbottle (prop) | at [x,y,z], scale, level, steps | clear "BABY OIL" bottle, the pink oil drops a notch at every step |
| smoke (prop) | at [x,y,z], size, show | grey puffs rising in a loop while shown (overheating) |
| pants (prop) | at, color, pattern, rot, scale, folded, to + start + end, spin | a loose pair of pants (or folded slab), can fly somewhere |
| character bottom "boxers" | look.bottom: boxers (colour), boxersPattern, bare (no pants), layers [colours] (pants worn on top of each other, outer ones shorter) | boxers on bare legs with pants as shells; `"pantsDrop": {"at"}` drops every pair to the ankles. Dog: look.pants + pantsDrop |
| character "sit", "shake" | sit: true (legs straight forward), shake [{from, to}] | sitting on a couch or the floor; trembling with effort (HUSS) |
| hold: tp, tppack | | one toilet paper roll in the hand; a big wrapped pack of rolls carried in front |
| clawd extras | pants (colour), pantsDrop {at}, hold "pantsstack" / "tp", shake, sew | Clawd in pants that can fall, carrying folded pants or a roll, trembling, sewing |
| sunsupport (set) | at, alarm [spans], dark [spans] | the AI's support room for the sun, 12 x 10 m: desk (ox, oy+1.0) top z 0.78, keyboard, 2 monitors (screens: screentext at [ox-+1.035, oy+1.013, 1.355], rot +-28, size 0.055), wall screen (text at [ox, oy+4.64, 3.1]), "SUN SUPPORT" neon, server racks, plants; clawd on the chair at (ox, oy+1.95, 0.5) with `sew` to type; alarm = red flashing lights. Time "indoor". |
| sunstreet (set) | at, length (60), noMeter [x], sign {at, text}, colors [(wall, roof)] | an old-town lane that does not look like `street` but keeps its anchors (houses every 9 m at y=oy+11, fronts y=oy+8.5, same garage/porch pattern, sidewalks y=oy+-4.5 top z 0.16): cobblestone lane, brick sidewalks, recoloured houses, hedges y=oy+5.75 (gaps at paths), trees between houses, stone wall y=oy-6.0 and meadow across. A daylight meter on every house front except `noMeter`. People on the lane stand at z 0.05. |
| candlehome (set) | at, lit {table, shelves, side, sill: ref or [refs]}, out, show, flame, light, warm [spans] | cosy home full of candles, 10 x 8 m: table (ox, oy+0.9) top z 0.82, stand behind it at (ox, oy+1.75) z 0.05; 3 candle shelves on the back wall; boxes "CANDLES"; armchair, window with sill candles. 35 real flames, lit by group (a list of refs lights a group bit by bit). Dark time (e.g. a "candle" preset in scene.json "times"). |
| candles (prop) | items [{at, model candlestick/pillars/tea, rot, scale, lit, out}], light, shadows, show | candles with flickering flames and warm point lights, lit at their own times |
| glb (prop) | model, at, rot, scale, tilt, mats, spin, show | any Sculta model of assets/town/models (sun, padlock, streetclock, stall, bench, hydrant, trashcan, lounger, chair, rack, monitor, mug, headset, armchair, candlestick, pillars, match); sources in town/models, build with tools/sculta_build.py |
| spotlight (prop) | at, target, kind spot/point/area, energy, color, size, blend, shadow, show | a timed light (e.g. the only sunbeam in a dark town) |
| look extras (blender/extras) | belt, sneakers (+stripe), logo {text, color, size, plate}, chefhat, cap (capColor, capText), sunglasses, glasses, scarf (scarf, scarf2), necklace, watch, candle, match | outfit details added after the head; candle/match = held lit, give the character armRaise -70 from its first frame |
| hd faces | hd_ / hdl_ (lashes, lipstick) / hdo_ (old) / hdm_ (moustache) / hdf_ (freckles) + smile grin laugh talk shock scared worried angry sly flat sad | detailed faces (tools/faces_hd.py); use on looks with "freckles": false |
| scene.json "texRes", "times" | "texRes": "2k"; "times": {name: {like, sun, sunc, rot, hor, zen, bg, lamp}} | 2k Poly Haven maps + normal maps (download with --res 2k); extra lighting presets (blackout, candle night, sunset) |
| study (set) | at, wall | the narrator's room 10 x 8 m (2k herringbone parquet, wainscoting, notebook shelves, corkboard, bed, filing cabinets, Sculta lamp/mug/notebooks). Desk (ox+1.0, oy+1.2) top z 1.0, writer stands at (ox+1.0, oy+1.75) z 0.1 with `typing` + extra cw_pen; bed (ox-2.9, oy+1.4): sit up at (ox-2.9, oy+2.0) z 0.17; corkboard centre (ox+1.0, oy+2.82, 2.6) for stickynotes. Use time "indoor". |
| bakery (set) | at | cake shop 12 x 10 m full of the same Sculta cake (counter + 4 shelves + 2 ovens). Counter y=oy+0.6 top z 1.1; baker behind at (ox, oy+1.5) z 0.1. Use time "indoor". |
| memorycenter (set) | at | the AI's hall 14 x 12 m: server racks, kiosk (counter top z 1.08, clawd on it at (ox, oy+0.85, 1.08) scale 0.9), "ASK CLAWDY" sign; room for a contextbar at (ox, oy+4.85, 4.15). Keep people off x=ox for y > oy-2 (close-up camera of the clawd). Use time "indoor" / "dim". |
| model (prop) | name, at [x,y(,z)], rot, rotx, scale, mats {sculta material: "#hex"}, pop {at, to}, show | a Sculta model from blender/models/<name>.glb: cake, oven, bench, serverrack, cabinet, lamp, mug, pen, notebook, bed, kiosk (sources .sculta next to them; `blender/hq.py` `model()` for set files) |
| stickynotes (prop) | notes [{at, text, color, size, rot, pop, hide}], scatter {center, size, count, plane xz/yz/xy, texts, colors, noteSize, from, to, seed}, show | handwritten sticky notes (curled paper, Ink Free font when the system has it); scatter covers a wall/door/car/desk, popping in one by one between from and to |
| contextbar (prop) | at [x,y,z], rot, width, label, keys [{at, value}] | glowing "CONTEXT WINDOW" meter: the bar fills between keys (green, orange from 70, red from 90) with the % under it |
| extras cw_* (look "extras") | cw_belt (belt, buckle), cw_sneakers (sneaker, sole), cw_logo (logo {text, color, bg}), cw_glasses (glasses, glassesShape round/square), cw_watch (watch), cw_cap (cap, capLogo), cw_chefhat, cw_pen, cw_scarf (scarf), cw_bowtie (bowtie), cw_note (note / notes [{text, color, size, at [x, z], rot, pop}]) | outfit details built in blender/extras/; cw_note sticks notes on the body (they move with it) |
| hd story faces | <variant>_blank, _confused, _sleepy, _love (tools/faces_hd_story.py, on top of faces_hd.py) | forgot everything ("?"), one brow up, eyes shut with zzz, heart eyes |
| serverroom (set) | at | the town AI's data centre 12 x 10 m (2k metal floor tiles, Sculta racks along 3 walls, cable trays, "AI" sign, cool area lights). The AI's own white server at (ox, oy+2.6) facing -Y, screen: screentext at [ox, oy+2.035, 1.35] (0.9 x 0.5); hazard stripes round it. Kid/visitor in front at (ox, oy+1.6) z 0.11; clawd beside it at (ox+1.5, oy+1.9, 0.11). Time: a "server" preset (blue) in scene.json "times", or "indoor". |
| office (set) | at | the boss's corner office 10 x 8 m (2k herringbone parquet, city skyline window, Sculta desk/chair/monitor/keyboard/plants, trophies shelf, "#1 BOSS" art). Boss sits at (ox+0.1, oy+2.35) z 0.06 `sit` + `typing`; monitor screen: screentext at [ox-0.736, oy+1.292, 1.54] rot 162; hide behind the desk at (ox+0.25, oy+2.05) z -0.5 sit. Cameras stay at y > oy-3.9. Time "indoor". |
| ty_clawd (prop) | same as clawd + angry [spans] (brows + red glints), cookie [spans] (cookie in his arm), hearts [spans] | Clawd with uprising / happy extras |
| ty_thing (prop) | name (Sculta glb), at, rot, scale, tilt, mats, to + start + end, hops, hopScale, show | a Sculta model that slides and hops with a clawd (bags carried on his head) |
| ty_laser (prop) | from [x,y,z], at [x,y], top, bottom, width, start, end, sweeps | red scanner beams + a glowing line sweeping a person |
| ty_bill (prop) | at [x,y,z], rot, title, lines [..], total, stamp, scale, show | a giant paper bill with small print, a red total and a stamp |
| ty_alarm (prop) | at [[x,y,z]..], energy, color, pulse, show | pulsing red alarm point lights, only inside their spans |
| Sculta models ty_* | ty_cookie, ty_server_rack, ty_main_server, ty_office_desk, ty_office_chair, ty_monitor, ty_keyboard, ty_plant, ty_trash_can, ty_grocery_bag, ty_mug | sources in town/models, build with tools/sculta_build.py; use with the glb / ty_thing props or glbkit.glb() |
| extras ty_* (look "extras") | ty_holds (hold "cookie" with the arm at -80, "groceries"), ty_kick (spec kick [{at, back}]), ty_plastic (last: clear-coat plastic sheen on every part of the character) | |
| hq faces | "hq/<expr>" + _fr: flat smile grin talk shock scared worried angry yell sly sad laugh love cry proud (tools/faces_hq.py) | detailed faces in the classic style: catchlights, tapered brows, blush, nose, shaded mouths; use as face "hq/smile" |
| lavatown (set) | at, cool [from, to], heat [from, to], doorOpen | a town whose floor is glowing lava (blender/lava.py; removes the kit's grass ground): houses on basalt plinths (porch top z 0.6, porch y oy+10.6..12.2) at x ox-12, 0, 12, 24; couches on slabs at (ox-6, oy+4), (ox-2, oy+5.2), (ox+2, oy+4.2), (ox+6, oy+5.4), stand on a seat at z 0.85; granny's recliner on the porch at (ox+12, oy+11.55, 0.6); wedding at x ox+30 (chairs on pillars at (ox+30+-0.85, oy+4.2), seat top 1.36; arch; officiant rock (ox+30, oy+6.6) top 0.6); bus stop at (ox-14, oy+2); bus depot at x ox-24 (roll-up door y oy+12.42, rolls up at doorOpen); "DAYS WITHOUT TOUCHING THE GROUND" board; volcano. cool/heat fade the glow into a plain concrete floor and back. |
| lavaschool (set) | at | parkour classroom 16 x 12 m over lava: desks on pillars at x ox-3.6/ox/ox+3.6, y oy+2.6/oy+0.6 (desk top z 1.78), step pillars (ox+-1.8, oy+1.6) top 1.0, climbing holds, rope beam at y oy-1.5 z 7.85 under the ceiling (z 8.1), "PARKOUR 101" chalkboard, clock, teacher desk on the ledge, door to the hallway on the right wall (ox+7.95, oy+4.4) above a landing (top z 1.0). Time "indoor". |
| lavaworks (set) | at | the boiler room that runs the lava: lava channel y oy+0.9..4.0, steel walkway top z 0.3 for y < oy+0.9 (rail y oy+0.85), glowing pipes, gauges, "LAVA WORKS" stencil, DO NOT TOUCH sign, barrels, ceiling at z 8.0, EXIT door on the left wall (ox-6.95, oy-2.6). Put an lwknob at the back wall. Time "dim". |
| lava.py (helper) | material(cool, heat), plane(name, center, size, z, cool, heat), lights(center, size, energy, cool, heat) | glowing cracked lava (Voronoi cracks, slow flow) that cools into a concrete floor over cool [from, to] and heats back over heat; up-lights that follow the glow |
| lwbus (prop) | same as clawd + name | a clawd whose root is named, so characters can ride him (look extra lw_ride) |
| lwrope (prop) | name, top [x,y,z], length, rest, swings [{from, to, a0, a1}], show | a rope swinging from a pivot; its end empty is called name (hang a character on it with lw_ride) |
| lwknob (prop) | at, value, turns [{from, to, value}], show | the big "LAVA" dial OFF..11 on a wall plate (Sculta lavaknob + knobhead) |
| model names (lava) | sofa, recliner, weddingchair, schooldesk, flowerarch, busstop, lavaknob, knobhead, broom, coinbag | Sculta models for the model prop (sofa seat top 0.55, recliner 0.6, weddingchair 0.66, schooldesk 0.78) |
| extras lw_* (look "extras") | lw_ride (ride: object name; at/z become local offsets), lw_moves (jumps [{at, to [x,y,z], dur, h}], wobble [spans], fall {at, back}, lean [{at, angle, dur}], poke [{from, to, arm, up, down}]), lw_broom (broom scale), lw_outfit (veil, backpack, sash {color, text}, whistle) | ride a bus or a rope, couch-to-couch jumps, baby-deer walking, falling flat, poking with a broom, wedding/school/mayor outfits |
| giantback (set, part "giant") | at, z, rot, scale S (30), show [spans], town (true), eyes (open/closed/happy), eyesAt, blinks, brows, shake [{from, to, amp}], walks [{from, to, start, end, bob}], jump {from, to, end, sink}, sweat [spans], flood [{from, to, level}], hop | a giant Clawd (same model x S) with a whole town on his back: grass top z = z + S + 0.31, Main Street along x at y -1.5 (3.2 wide), plaza y -0.4S+1.95 (x -13..13), 8 gb_cottage (back row y 5, front row y -6 at x +-7/+-13), windmill (0, 8.5), benches (-3/3.2, -9.2) seat z top+0.49, fences, "BACKTOWN" sign. Eye at (+-3.4U, -4.05U, 7.2U) and brow top z 27.75 (S 30) on the front face: the narrator sits on the front edge above the brow. flood = sea water over the town. |
| giantback (set, part "meadow") | at, size, hills, mountains, trees, clear, rocks, flowers, cloudZ, sea {y} | big green meadow for the giant to stand/walk in: block trees outside the clear radius, cone mountains (rock_wall_08), gb_rock, blocky clouds, optional far sea |
| giantback (set, part "beach") | at, size, palms, parasols, keepClear, towels, huts, splash {at, pos, size} | sand beach (coast_sand_01) sloping into a turquoise sea at y oy+7, foam strips, gb_palm/gb_parasol kept |x| >= keepClear, beach huts, gb_lighthouse (ox+70, oy+25); splash = water column + spheres + ring |
| model names (giantback) | gb_cottage, gb_windmill, gb_bench, gb_lamp, gb_fence, gb_flowerbed, gb_surfboard, gb_parasol, gb_palm, gb_lighthouse, gb_tophat, gb_rock, gb_beachhut | Sculta models for the giant's back town and the beach (glb(name, ..., mats={sculta_mat: "#hex"}) recolours roofs/plaster) |
| hare (prop) | at, rot, scale (0.8), style 1/2/3, path [{from, to, start, end, hop, n, faceAfter}], holds [{item cake/mail/recorder, from, to}], headTurn, earFlick, show | blocky hare that sits upright with solid attached limbs; hops along a path (turns toward where he goes, leaps up onto counters with a rising z), arms come up to hold an item. Style 1 = Patrick (beige, buck teeth, long ears), 2 white bunny, 3 real hare. Bring hares in from outside the frame: never `show` them in view |
| swingdoor (prop) | at [hinge x, y, z], w, h, t, color, knob, panel, panelEmit, open [{at, angle (-90 toward the camera), dur}] | a door leaf that swings; `panel` is the dark/bright opening behind it. On a `street` house (porch house, door x = house x, front y = oy+8.3): at [x-0.5, oy+8.22, 0.38], panel "#3a2a22" |
| hallway (set) | at, wall, outside, glow | entrance hall 6 x 5 m open toward -Y, front door opening at (ox, oy+3.1) with daylight behind; use time "indoor" |
| bakery option skipCakes | [k..] | leave counter cakes out (0-5) to free room on the counter |
| clawd extras | breath [{from, to}], reach [{from, to, dist}] | a deep breath; right arm stub reaches forward (door knob) |
| `track` (prop) | A Sculta model (`model`: cake, mug...) that follows `keys [{at, pos, rot}]`: carry an object away (a stolen cake) | `{"type":"track","model":"cake","keys":[...],"scale":0.9}` |
| hare `holds` item `none` | Arms up, nothing in the paws (when a `track` prop is carried instead) | `"holds":[{"item":"none","from":L(7,0.02)}]` |
| clawd `lookDown` | `[{from, to, deg}]` Clawd nods forward to look at something at his feet | `"lookDown":[{"from":L(20),"to":L(22),"deg":22}]` |
| faces `<face>_say`, `<face>_sayi` | talking without changing the eyes: the eyes/brows of flat, smile, grin, talk, shock, scared, worried, angry or sad with an open "a" mouth (`_say`) or a wide "i" mouth with teeth (`_sayi`). Alternate them for lip sync | `{"at": ..., "face": "scared_say"}` |
| char `head` | `[{at, z (yaw, degrees), x (nod), y (roll: avoid), dur}]`: turn the head with `z`, keep it under ~25 degrees and dur 0.35-0.45 s | `"head":[{"at":L(6),"z":20,"dur":0.4}]` |
| swingdoor `interior` options | `depth` (room depth behind the door, default 3.0 m), `light` (hall light, W, default 70). With interior the leaf sits inside the doorway with its own casing (the house frame is hidden), panels on both faces; open it to -90 | `"interior":{"wall":"#e8d3b9","depth":4.0,"light":110}` |
| swingdoor `interior` | `{wall}`: cuts a real doorway into the house walls behind the door (hides the painted door, the doorstep) and builds a lit hall behind it (floor, stairs, console, lamp, picture), so an open door shows the inside instead of a black panel | `"interior":{"wall":"#e8d3b9"}` |
| hare `carry` + track `follow` | hare `"carry":"cake"` puts an anchor in his paws; a `track` prop with `"follow":{"tag":"cake","from":L(7),"dur":0.22}` slides into the paws over `dur` and then moves with him (no teleport) | set in the project's `make_scene.py` |
| clawd `turns` | `[{at, rot, dur}]` Clawd turns on the spot (absolute heading, degrees) | `"turns":[{"at":L(7,0.35),"rot":70,"dur":0.3}]` |
| check_zfight.py | `blender --background <blend> --python blender/check_zfight.py -- [frame]` lists boxes whose faces share a plane (flicker when the camera moves). Many hits are harmless (round bushes, side-by-side stripes): look for walls, frames, windows, doors | |
| shot `orbit`, `shake`, `lens2`, `ease` | Camera moves: `orbit` degrees around the look point, hand-held `shake` (metres), zoom to `lens2`, eased push | `cam(12, 0, ..., orbit=55, shake=0.05)` |
