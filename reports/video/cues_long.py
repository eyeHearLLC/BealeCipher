"""Sound for the 30-minute version. score.py supplies every name used here; the times match shots_long1.js to shots_long5.js.
The music stops before anything that has to land, and a few places have no sound at all but the voice."""
ABC = "abcdefghiijklmmno"


def abc_at(c, line, letters=ABC):
    x, out, k, ln = c.lines[line]["say"].lower(), [], -1, c.lines[line]
    for ch in letters:
        k = x.index(ch, k + 1)
        out.append(c.a + spoken_at(ln, k))
    return out


def dig(t0, t1, every=1.9, g=.8):
    """A pick at work, a little uneven."""
    i, t = 0, t0
    while t < t1:
        shovel(t, g * (1 if i % 3 else .7), -.15 + .1 * (i % 4))
        i, t = i + 1, t + every + .22 * ((i * 7) % 5 - 2) / 2


def slam(t, g=1.0):
    hit(t, g); clack(t, .7 * g)


def alphabet(ts, letters, g=1.0):
    """Letters read out: each on its string of the harp."""
    run([t - .02 for t in ts], letters, g)


S = {k: Clock(k) for k in ("night page box gold key dig me experts count alpha fake walk list digits shapes solve claims sale check library coin reach future record voice market "
                           "board story mind end close").split()}

# ---- 1. the hole, 1899 ---------------------------------------------------------------------------------------------
c = S["night"]
night(c.a, c.b + .5, 1.25); fire(c.a, c.L(3), .5)
dig(c.a + .8, c.L(2) - .4); music(c.L(1), c.L(3) + 1.2, "dread", .75, a=3, r=1.2)
whoosh(c.L(2) - .4, 1.0, .7); dig(c.L(3) + .1, c.E(3) - .5, 1.5)
hollow(c.E(3) + .28, 1.15)                                    # nothing else for four seconds
music(c.L(5) - .4, c.b, "dread", .8, a=1.0, r=1.0, start=2)

# ---- 2. the page ---------------------------------------------------------------------------------------------------
c = S["page"]
swell(c.a, 1.6, .7); slam(c.a, .8)
music(c.a, c.W(3, "dynamite") - .2, "quest", .95, a=.4, r=.4)
paper(c.L(1) - .3, .9); paper(c.L(2) - .2, .6)
boom(c.W(3, "dynamite"), 1.0); engine(c.W(3, "with a bulldozer") - .2, c.W(3, "and once"), 1.0, 21); engine(c.W(3, "with a backhoe") - .2, c.E(3), 1.0, 29); clack(c.W(3, "church"), 1.4)
music(c.L(4) - .2, c.E(5) + .3, "tension", .85, a=.8, r=.4); keys(c.W(4, "big computer"), c.W(4, "big computer") + 2.4, 24, .5)
g0 = c.W(6, "you get gibberish") + .2
keys(g0, c.W(6, "until"), 17, .55); music(c.L(6), c.W(6, "until") - .3, "dread", .8, a=.6, r=.5, start=2)
at = abc_at(c, 7, "abcdefg") + abc_at(c, 8, "hiijk") + abc_at(c, 9, "lmmno")
alphabet(at, ABC)
music(c.L(10) - .4, c.L(11) - .1, "wonder", 1.0, a=.6, r=.4)
hit(c.L(11) - .1, .9); music(c.L(11) - .1, c.b - .2, "dark", .9, a=.5, r=1.8)

# ---- 3. the box ----------------------------------------------------------------------------------------------------
c = S["box"]
hoofs(c.a, c.L(1) + 3.5, .5); wind(c.a, c.L(2), .7)
music(c.a + .2, c.L(4) - .4, "warm", .95, a=1.0, r=1.0)
pen(c.W(1, "for the winter") + .1, c.E(1) + .15, 1.0); door(c.L(1) + 1.6, .8, .5)
hoofs(c.L(3) - .2, c.L(3) + 2.6, .7); lock(c.W(3, "locked"), .9)
paper(c.L(4) - .1, .8); pen(c.L(4) + .4, c.L(4) + 5.5, .6); music(c.L(4) - .2, c.L(5) - .1, "dark", .75, a=.8, r=.6)
for k, w in enumerate(("no beale", "no friend", "no key")):
    hit(c.W(5, w), .55 + .12 * k)
clock(c.L(6) - .8, c.L(6) + 2.6, 1.1)
lock(c.E(6) - .25, 1.3); door(c.E(6) + .1, 1.2, 1.2)
music(c.L(7) - .1, c.b, "wonder", .95, a=.8, r=1.0); paper(c.W(7, "two letters"), .5); paper(c.W(7, "three sheets"), .6)

# ---- 4. the gold ---------------------------------------------------------------------------------------------------
c = S["gold"]
music(c.a, c.W(2, "it was gold") - .3, "quest", .95, a=.8, r=.4, start=1)
hoofs(c.L(1) + 1.8, c.L(1) + 8.4, 1.0); wind(c.L(1), c.L(2), .9); fire(c.L(2) - .3, c.L(3) - .2, 1.0)
swell(c.W(2, "it was gold") - .1, 1.6, .8); note(c.W(2, "it was gold") - .05, 7, .9); note(c.W(2, "it was gold") + .15, 11, .7)
dig(c.L(3), c.L(3) + 3.0, .8, .8); music(c.L(3) - .3, c.W(4, "but when") - .1, "warm", .9, a=.6, r=.5)
hoofs(c.L(4), c.L(4) + 4.5, .5); down(c.W(4, "the cave was no good") - .1, 1.4, .8)
dig(c.L(5), c.L(5) + 2.6, 1.1, .7); pen(c.W(5, "wrote"), c.W(5, "page one") - .1, 1.0)
for i, w in enumerate(("page one", "page two", "page three")):
    clack(c.W(5, w), 1.0, -.4 + .4 * i); paper(c.W(5, w) - .1, .4)
music(c.L(5) - .2, c.b - .3, "wonder", .9, a=.8, r=1.2)

# ---- 5. the key ----------------------------------------------------------------------------------------------------
c = S["key"]
music(c.a, c.L(2) - .2, "quest", .85, a=1.0, r=.8)
pen(c.W(0, "whose name") + .1, c.L(1) - .3, .7)
paper(c.L(1) + .2, .4); paper(c.L(1) + .9, .4); paper(c.L(1) + 1.5, .4); hit(c.W(1, "declaration") - .1, .5)
clock(c.E(2) + .3, c.L(3) - .5, .9)                           # time to try it
for i, (w, k) in enumerate((("the letter i", 8), ("the letter h", 7), ("the letter a", 0))):
    whoosh(c.L(3 + i) - .3, .9, .9, -.2); clack(c.W(3 + i, w) - .1, .9, .3); note(c.W(3 + i, w), k, .85)
music(c.L(6) - .3, c.L(8) - .2, "wonder", 1.05, a=.8, r=.8); keys(c.L(6) - .1, c.L(6) + 6.5, 20, .55)
for w in ("two thousand", "five thousand", "thirteen thousand"):
    clack(c.W(7, w), 1.3); clack(c.W(7, w) + .12, 1.0, .3)
music(c.L(8), c.E(9) + .1, "quest", .9, a=.4, r=.3); clack(c.L(8), .9)
down(c.L(10) + .3, 1.6, .7)
music(c.L(11) - .4, c.b, "dark", .85, a=.8, r=1.0); lock(c.W(11, "a trap") - .05, .9)

# ---- 6. the diggers ------------------------------------------------------------------------------------------------
c = S["dig"]
for i in range(8):
    clack(c.a + .42 + i * .45, .9, -.4 + .1 * i)
paper(c.L(0) + 3.9, .7); music(c.a, c.L(1) - .1, "quest", .85, a=.6, r=.8)
night(c.L(1) - .2, c.W(4, "blew up") - .4, 1.1); dig(c.L(2) - .1, c.L(2) + 2.6, 1.2)
down(c.W(2, "nothing underneath") - .1, 1.5, .9); music(c.L(3) - .3, c.L(4) - .3, "dread", .85, a=.8, r=.8); whoosh(c.W(3, "two feet") - .2, .6, .9, -.5)
fire(c.L(4) + 1.5, c.W(4, "blew up") - .3, .7); boom(c.W(4, "blew up") - .05, 1.2)
wind(c.L(5) - .8, c.L(6) - .2, .9); music(c.W(5, "but remember") - .1, c.L(6) - .2, "dread", .7, a=.5, r=.6, start=3)
music(c.L(6) - .2, c.L(9) - .2, "quest", .9, a=.5, r=.6)
engine(c.L(6), c.L(6) + 5.6, .7, 34, slow=c.L(6) + 3.9); clack(c.W(6, "coal"), 1.2)
engine(c.W(7, "and brought"), c.W(7, "he found"), 1.0, 21); hollow(c.W(7, "a car") - .1, .5)
keys(c.L(8) + .2, c.L(8) + 3.6, 14, .8); dig(c.W(8, "sinking") - .1, c.W(8, "he found") - .5, 1.1, .8); down(c.W(8, "he found nothing") + .1, 1.4, .8)
night(c.L(9) - .1, c.L(10) - .2, 1.1); engine(c.W(9, "she took a"), c.W(9, "she found"), 1.0, 29); music(c.L(9) - .1, c.L(10) - .2, "tension", .75, a=.6, r=.6)
hit(c.W(9, "human bones") - .05, .6)
wind(c.L(10) - .2, c.E(10) + .4, .8); music(c.L(10) - .2, c.W(10, "the treasure had") - .2, "warm", .85, a=.8, r=.5)
whoosh(c.L(11) - .3, .6, 1.0, -.5)
hit(c.L(12) - .15, .6); music(c.L(12) - .2, c.b, "dread", .85, a=.4, r=1.0)

# ---- 7. me ---------------------------------------------------------------------------------------------------------
c = S["me"]
music(c.a + .2, c.L(3) - .1, "warm", 1.0, a=1.2, r=.8)
paper(c.W(1, "handed me"), .8); pen(c.W(1, "over the years"), c.W(1, "none of"), .9)
keys(c.L(2) + .8, c.L(2) + 5.6, 12, .55)
music(c.L(3) - .1, c.b, "dark", .75, a=.6, r=1.0)

# ---- 8. the experts ------------------------------------------------------------------------------------------------
c = S["experts"]
music(c.a, c.L(2) - .2, "tension", .8, a=.8, r=.6); switch(c.L(1) - .1, .8); switch(c.W(1, "herbert") - .1, .8)
hum(c.L(2) - .2, c.W(2, "for real") - .2, 1.6); keys(c.L(2) + 2.2, c.L(2) + 7.4, 22, .5); hit(c.W(2, "for real") - .1, .7)
music(c.L(3) - .2, c.L(4) - .3, "quest", .9, a=.5, r=.5); keys(c.W(3, "tried it on"), c.W(3, "and out came"), 20, .55)
t0 = c.W(3, "and out came")
run([t0 + .3 + i * .16 for i in range(9)], range(9), .5)
hit(c.W(3, "probably a hoax") - .1, .6)
switch(c.L(4) - .2, .9); switch(c.W(4, "two experts") - .1, .9)
music(c.L(5) - .1, c.L(6) - .2, "tension", .75, a=.5, r=.5); note(c.W(5, "an f") - .1, 5, 1.0); note(c.W(5, "an f") + .12, 6, .5); clack(c.W(5, "an f"), 1.2)
music(c.L(6) - .1, c.E(6) + .2, "dread", .75, a=.5, r=.2); pen(c.L(6), c.L(7) - .4, .7); slam(c.L(7) - .15, 1.0)

# ---- 9. the bad count ----------------------------------------------------------------------------------------------
c = S["count"]
clock(c.E(0) + .3, c.L(1) - .2, 1.0)                          # time to answer
clack(c.W(1, "said one"), 1.0, -.3); clack(c.W(1, "said two"), 1.2, .3); hit(c.W(1, "said two"), .5)
music(c.L(2) - .2, c.W(3, "page two falls") - .2, "tension", .85, a=.6, r=.4)
for i in range(14):
    clack(c.W(2, "every single") + i * .1, .7, -.6 + .09 * i)
down(c.W(3, "page two falls") - .05, 1.8, 1.0); keys(c.W(3, "only four"), c.W(3, "only four") + 2.0, 20, .45)
music(c.L(4) - .2, c.L(5) - .4, "quest", .9, a=.5, r=.3); keys(c.L(4) + 1.0, c.L(4) + 7.4, 13, .45)
swell(c.L(5) - .2, 1.6, .9); hit(c.L(5) - .2, .8); music(c.L(5) - .2, c.L(6) - .3, "wonder", 1.0, a=.2, r=.8)
music(c.L(6) - .1, c.b, "dark", .85, a=.6, r=.8); hit(c.W(6, "it's a fingerprint"), .7)

# ---- 10. the alphabet ----------------------------------------------------------------------------------------------
c = S["alpha"]
# the run with its mistake, as the first codebreaker saw it
o = c.lines[0]["say"].lower().index("a, b, f")
alphabet([c.a + spoken_at(c.lines[0], o + 3 * k) for k in range(7)], "abfdefg", .8)
music(c.L(1) - .2, c.L(2) - .5, "tension", .75, a=.5, r=.6); down(c.W(1, "it falls apart") - .1, 1.6, .8)
swell(c.L(3) - .2, c.L(3) - c.E(2) - .1, 1.0)                 # the bad counting goes back in
t0 = c.L(3) - .15
hit(t0, .7)
run([t0 + .1 + i * .13 for i in range(17)], ABC, .7)
for i in range(17):
    clack(t0 + .06 + i * .13, .22, -.5 + .06 * i)
music(c.L(3) + 1.6, c.L(6) - .3, "wonder", .95, a=1.2, r=.8)
for ln, w in ((4, "aaabbcdeffi"), (5, "abbbccccdde")):
    o = c.lines[ln]["say"].lower().index(", ".join(w))
    alphabet([c.a + spoken_at(c.lines[ln], o + 3 * k) for k in range(len(w))], w, .7)
music(c.L(6) - .1, c.E(6) - .1, "dark", .75, a=.6, r=.3)      # then nothing, while you decide
music(c.L(7) - .1, c.L(8) - .2, "wonder", .85, a=.5, r=.5, start=2)
music(c.L(8) - .1, c.b, "dread", .7, a=.4, r=1.0)

# ---- 11. how to fake a cipher --------------------------------------------------------------------------------------
c = S["fake"]
music(c.a, c.E(2) - .3, "quest", .8, a=.6, r=.5); pen(c.a + .4, c.W(0, "you need a t") - .3, .8); pen(c.W(0, "so you hunt"), c.W(0, "then an h"), .9)
for w, i in (("you need a t", 19), ("then an h", 7), ("then an e", 4)):
    note(c.W(0, w), i, .7)
for k in range(5):
    whoosh(c.L(1) + .4 + k * .85, .5, .7, -.5 + .25 * k)
go = c.L(3)
for w, i in (("one word that starts", 0), ("one that starts", 1), ("one with c", 2)):
    note(c.W(3, w), i, .9); tick(c.W(3, w) + .5, 1.2, .4)
music(go - .2, c.L(5) - .1, "dark", .8, a=.5, r=.6); pen(c.L(4) + 1.0, c.E(4), 1.2)
for i, w in enumerate(("one forty-seven", "four thirty-six", "one ninety-five", "three twenty", "thirty-seven")):
    note(c.W(4, w), i, .6); clack(c.W(4, w), .6)
music(c.L(5) - .1, c.b, "tension", .75, a=.5, r=.6); hit(c.W(5, "unless they") - .1, .6)

# ---- 12. what would have to be true --------------------------------------------------------------------------------
c = S["walk"]
music(c.a, c.L(2) - .2, "warm", .75, a=.8, r=.8)
run([c.L(1) + 3.2 + i * .36 for i in range(9)], [0, 0, 1, 2, 2, 3, 4, 4, 5], .5)
music(c.L(2) - .2, c.L(3) - .2, "quest", .85, a=.5, r=.5); swell(c.W(2, "thirty-four") - .1, 1.2, .6); clack(c.W(2, "thirty-four"), 1.1); clack(c.W(2, "thirteen percent"), 1.0)
music(c.L(3) - .1, c.L(4) - .1, "tension", .85, a=.5, r=.3)
for k in range(46):
    tick(c.W(3, "three hundred and sixty") + k * .14, .7, -.7 + .03 * k)
for w in range(3):
    down(c.W(4, "nothing", w) + .05, .7, .5)
swell(c.L(5) - .1, 1.4, 1.1); slam(c.L(5) - .1, 1.1)          # one spike
music(c.L(5) + .2, c.L(7) - .2, "theme", 1.0, a=.8, r=.8)
music(c.L(7) - .1, c.W(8, "it stops") - .05, "tension", .85, a=.5, r=.05)
run([c.W(7, "it looks like running") + i * .17 for i in range(12)], range(12), .5)
switch(c.W(8, "it stops") + .05, 1.0); wind(c.W(8, "it stops") + .4, c.b, .8)

# ---- 13. the list --------------------------------------------------------------------------------------------------
c = S["list"]
music(c.a, c.L(3) - .2, "quest", .8, a=.8, r=.6, start=3)
clock(c.E(3) + .2, c.L(4) - .3, 1.0)                          # count the letters
for i in range(29):
    clack(c.W(4, "john walker") + i * (c.W(4, "that's twenty") - c.W(4, "john walker")) / 29, .55, -.6 + .04 * i)
hit(c.W(4, "that's twenty"), .5)
keys(c.L(5) + .6, c.L(5) + 8.0, 22, .5); music(c.L(5) - .1, c.E(5) + .1, "tension", .85, a=.5, r=.2)
switch(c.L(6) - .1, 1.1)
music(c.L(7) - .1, c.L(8) - .1, "dark", .7, a=.5, r=.5)
music(c.L(8) - .1, c.b, "quest", .85, a=.5, r=1.0); pen(c.W(8, "write w"), c.W(8, "give the"), 1.0); swell(c.W(8, "now the list") + .2, 1.0, .6); clack(c.W(8, "ninety-eight"), 1.2)
down(c.W(9, "that's a warning"), 1.4, .6)

# ---- 14. twenty digits ---------------------------------------------------------------------------------------------
c = S["digits"]
clock(c.E(0) + .1, c.L(1) - .3, 1.1)                          # say them out loud
music(c.L(1) - .1, c.L(4) - .3, "quest", .85, a=.8, r=.4)
for k in range(10):
    clack(c.W(1, "with real dice") + .1 * k + .02 * (k * 3 % 5), .8, -.5 + .1 * k)
note(c.W(1, "have a double"), 7, .6); note(c.W(1, "have a double") + .18, 7, .6)
clack(c.W(3, "sixty-two"), 1.0, -.2); clack(c.W(3, "twenty-eight"), 1.1, .2)
slam(c.L(4) - .05, 1.0)                                       # got him
music(c.L(5) - .3, c.W(5, "and it does") - .1, "tension", .8, a=.5, r=.1); down(c.W(5, "and it does"), 1.8, 1.0)
music(c.L(6) - .1, c.L(8) - .2, "warm", .8, a=.6, r=.7); pen(c.L(6), c.W(6, "so it can't tell"), .6)
hum(c.L(8), c.W(8, "but made-up"), 1.5); keys(c.L(8) + 1.0, c.L(8) + 5.0, 20, .45); switch(c.W(8, "but made-up") + .2, .9); hit(c.W(8, "not random doesn't") - .1, .6)

# ---- 15. two shapes ------------------------------------------------------------------------------------------------
c = S["shapes"]
music(c.a, c.E(1) - .2, "wonder", .8, a=.8, r=.4)
clock(c.E(1) + .2, c.L(2) - .3, 1.0)                          # which one is real?
hit(c.L(2) - .1, .6); music(c.L(2), c.L(4) - .2, "quest", .85, a=.5, r=.6, start=2)
for k in range(20):
    tick(c.W(3, "page two repeats") + k * .11, .7, -.5 + .02 * k)
for k in range(2):
    clack(c.W(3, "page three repeats") + .7 + k * .3, .9, .4)
pen(c.L(4) + .5, c.W(4, "i kept"), .7); music(c.L(4) - .1, c.L(5) - .2, "tension", .85, a=.5, r=.3)
for k in range(22):
    clack(c.L(5) + .05 + k * .05, .6, -.6 + .05 * k)
hit(c.L(5) + 1.15, .7); music(c.L(5) + 1.2, c.W(6, "but there's") - .2, "theme", .8, a=.6, r=.4)
music(c.W(6, "somebody careful") - .1, c.b, "dread", .8, a=.5, r=1.0); pen(c.L(6), c.E(6), .6); down(c.W(8, "weak") - .05, 1.4, .8)

# ---- 16. make a solution -------------------------------------------------------------------------------------------
c = S["solve"]
music(c.a, c.L(2) - .3, "quest", .9, a=.6, r=.4)
for k in range(43):
    tick(c.W(1, "so each one") + k * .09, .6, -.6 + .03 * k)
for k in range(43):
    clack(c.L(2) + k * (c.E(2) + .4 - c.L(2)) / 43, .5, -.6 + .03 * k)
hit(c.L(3) - .1, .8); music(c.L(3) - .1, c.L(4) - .3, "theme", 1.0, a=.2, r=.4)
music(c.L(4) - .1, c.E(4) + .2, "tension", .85, a=.5, r=.3); clack(c.W(4, "i made it"), 1.2)
keys(c.E(4) + .3, c.L(5) - .2, 24, .6); down(c.L(5) - .05, 2.0, 1.1); music(c.L(5) + 1.6, c.b, "dark", .75, a=.8, r=.8)

# ---- 16b. the people who have solved it ----------------------------------------------------------------------------
c = S["claims"]
music(c.a, c.L(1) - .3, "quest", .8, a=.4, r=.5)
for k in range(18):
    paper(c.a + .35 + k * .45, .34, .3)
night(c.L(1) - .1, c.W(1, "they found") - .2, .5); dig(c.L(1) + .2, c.W(1, "they found") - .3, .8, .8)
for k in range(3):
    clack(c.W(1, "clothes hangers") + .2 + k * .16, .7, -.4 + .1 * k)
    clack(c.W(1, "and horseshoes") + .25 + k * .16, 1.1, .2 + .1 * k)
wind(c.L(2) - .1, c.W(2, "in that solution") - .2, .5); music(c.L(2) - .1, c.W(2, "it was empty") - .2, "wonder", .8, a=.6, r=.2)
down(c.W(2, "it was empty"), 1.6, .8); hit(c.W(2, "in that solution") - .1, .6)
for k, w in enumerate(("is an s", "also an e", "and an r", "an h", "and an n")):
    clack(c.W(2, w), 1.0, -.4 + .2 * k)
for w in ("if a number", "you can make", "anything you"):
    for k in range(12):
        clack(c.W(3, w) - .05 + k * .022, .35, -.4 + .07 * k)
music(c.L(4) - .1, c.b, "tension", .75, a=.5, r=.8); paper(c.W(4, "a nondisclosure") - .4, 1.0); pen(c.W(4, "a nondisclosure") + .6, c.E(4), .6)

# ---- 16c. the one that is for sale ---------------------------------------------------------------------------------
c = S["sale"]
music(c.a, c.L(1) - .3, "quest", .85, a=.6, r=.5); lock(c.a + .4, .8); tack(c.W(0, "for two point") - .05); tack(c.W(0, "full refund") - .05)
music(c.L(1) - .1, c.L(2) - .3, "tension", .75, a=.5, r=.5)
for k in range(5):
    tack(c.W(1, "a few things") - .08 + k * .22)
for k in range(20):
    clack(c.W(2, "no sooner") - .1 + k * .07, .5, -.5 + .05 * k); tick(c.L(3) + .35 + k * .05, .5, -.5 + .05 * k); tick(c.W(3, "on page three") - .1 + k * .05, .5, -.5 + .05 * k)
music(c.L(2) - .1, c.L(4) - .3, "quest", .75, a=.5, r=.3)
for k in range(20):
    clack(c.W(4, "peanut") - .1 + k * .06, .7, -.5 + .05 * k)
a, b = c.L(5) + .2, c.W(5, "every one") - .1
for k in range(int((b - a) * 4)):
    clack(a + k / 4, .7, .3 * (-1) ** k)
hit(b, .8)
for k in range(3):
    clack(c.W(6, "n, o, e") - .1 + k * .32, 1.0, -.4 + .1 * k); clack(c.W(6, "s, e, d") - .1 + k * .32, 1.0, .2 + .1 * k)
music(c.W(6, "i looked through") - .1, c.L(7) - .2, "wonder", .8, a=.6, r=.5); note(c.W(6, "turned up twice"), 4, .8); note(c.W(6, "turned up twice") + .2, 4, .8)
paper(c.L(7) - .05, .8); down(c.W(7, "and never once"), 1.2, .6)
music(c.L(8) - .1, c.L(9) - .2, "quest", .8, a=.5, r=.2)
for k in range(10):
    tick(c.W(8, "you'd see") - .1 + k * .16, .8, -.4 + .08 * k)
down(c.L(9) - .05, 1.6, .7); music(c.L(9) + .5, c.L(10) - .3, "tension", .7, a=.6, r=.5)
music(c.L(10) - .1, c.W(10, "but page two has") - .3, "wonder", .85, a=.5, r=.4); clack(c.W(10, "a hundred and thirty"), 1.0); paper(c.W(10, "but page two has") - .1, .9)
hit(c.L(11), .5); whoosh(c.W(11, "it was printed") - .1, 1.2, .9, -.3); hit(c.W(11, "it was printed") + 1.1, .7)
music(c.L(12) - .1, c.L(13) - .3, "tension", .8, a=.6, r=.5); paper(c.W(12, "what about the refund") - .1, .8)
for w in ("who decides", "how long", "what you get"):
    pen(c.W(12, w), c.W(12, w) + .5, .9)
for k in range(5):
    tack(c.L(13) + .15 + k * .42)
music(c.W(13, "and there's a way") - .1, c.L(14) - .3, "warm", .85, a=.8, r=.5); whoosh(c.W(13, "hand the key") - .1, 1.0, .5, -.2); note(c.W(13, "and say yes"), 7, .8)
music(c.L(14) - .1, c.b, "dread", .75, a=.5, r=.9); tack(c.W(14, "it's a claim") - .05)

# ---- 16d. three questions ------------------------------------------------------------------------------------------
c = S["check"]
music(c.a, c.L(4) - .3, "quest", .8, a=.5, r=.4)
for k in range(3):
    switch(c.W(0, "three questions") - .1 + k * .18, .8)
slam(c.W(1, "the actual book") + .3, .6)
for k in range(4):
    clack(c.L(2) + .5 + k * .55, .9, -.3 + .2 * k)
keys(c.L(3) + .4, c.W(3, "and get the same") + .5, 14, .6); hit(c.W(3, "and get the same") + .7, .5)
music(c.L(4) - .1, c.L(5) - .2, "theme", .85, a=.4, r=.4)
for k, w in enumerate(("the key is", "the numbers keep", "and you did")):
    switch(c.W(4, w) - .1, .9); note(c.W(4, w), [0, 2, 4][k], .7)
note(c.W(4, "it passes"), 7, .9); down(c.L(5) - .05, 1.6, .8)
music(c.L(6) - .1, c.L(7) - .2, "wonder", .85, a=.5, r=.4)
for w in ("the key is", "with his count", "run it"):
    switch(c.W(6, w) - .1, .9)
run([c.W(6, "seventeen letters") - .6 + i * .06 for i in range(17)], ABC, .6)
down(c.L(7) - .05, 1.6, .7); music(c.L(7) + .3, c.b, "dread", .75, a=.6, r=1.0)

# ---- 17. the library -----------------------------------------------------------------------------------------------
c = S["library"]
music(c.a, c.E(3) - .2, "wonder", .85, a=1.0, r=.5); paper(c.L(1) + .3, .8)
for k in range(5):
    whoosh(c.W(2, "then you slide") + k * .95, .5, .6, -.4 + .2 * k); clack(c.W(2, "then you slide") + .45 + k * .95, .6)
clock(c.E(3) + .1, c.L(4) - .3, .9); swell(c.L(4) - .1, 1.2, .8); slam(c.L(4) - .1, .9); note(c.L(4), 7, .9)
music(c.L(5) - .1, c.L(6) - .1, "quest", 1.0, a=.6, r=.15, start=1); wind(c.L(5), c.L(6) - .2, .8, 1400)
for k, t in enumerate((c.W(6, "alarm"), c.L(7), c.W(7, "and another", 0) + .55, c.W(7, "and another", 1) + .1)):
    alarm(t, 1.0, 84 + k)
for k in range(26):
    alarm(c.W(7, "two thousand") + 4.0 * (k / 26) ** .75, .35 + .02 * k, 76 + (k * 5) % 14)
music(c.L(7) + .2, c.L(8) - .3, "tension", .9, a=.5, r=.5); switch(c.L(8) - .5, .8)
music(c.L(8) - .1, c.L(10) - .2, "dark", .75, a=.6, r=.8); paper(c.L(8) + .4, .6); paper(c.L(9) + .2, .6)
run([c.W(9, "they're in") + i * .22 for i in range(9)], range(9), .45)
switch(c.W(10, "keys found") - .1, .8); down(c.W(10, "zero") - .05, 1.8, .9)

# ---- 18. the coin --------------------------------------------------------------------------------------------------
c = S["coin"]
wind(c.L(1) - .4, c.L(4), .9); hum(c.L(2) - .2, c.E(2) + .6, 2.2)
dig(c.W(3, "before you start"), c.E(3) - .4, .8, .9); clack(c.W(3, "bury a coin") + .55, 1.4); note(c.W(3, "bury a coin") + .55, 11, .5)
music(c.L(4) - .2, c.L(6) - .2, "warm", .9, a=.8, r=.7)
hum(c.L(4), c.W(4, "i buried") - .1, 1.6)
for k in range(4):
    beep(c.W(4, "i buried a coin") + .5 + k * .26, 1.2)
for w in ("that idea is", "it's evidence", "the test is too"):
    clack(c.W(5, w), 1.0)
pen(c.L(6) + .2, c.W(6, "roughly a third") - .1, .8); music(c.L(6) - .1, c.L(7) - .1, "quest", .8, a=.5, r=.4)
for w in ("roughly a third", "about a fifth", "and more than a third"):
    clack(c.W(6, w), 1.0); tick(c.W(6, w) + .2, 1.0)
down(c.L(7) + 1.0, 1.4, .6); music(c.L(7), c.b, "dread", .7, a=.8, r=.8)

# ---- 19. how far it reaches ----------------------------------------------------------------------------------------
c = S["reach"]
music(c.a, c.L(3) - .1, "wonder", .8, a=.8, r=.6)
for k in range(12):
    clack(c.W(1, "i searched") + .2 + k * .14, .8, -.6 + .1 * k)
for k in range(10):
    tick(c.W(2, "ten. so") + k * .1, 1.0, -.4 + .08 * k)
music(c.L(3) - .1, c.L(5) - .2, "tension", .75, a=.6, r=.6); down(c.W(3, "four percent"), 1.2, .7)
clack(c.W(4, "no."), 1.1); door(c.W(5, "but the numbers") + .3, 1.4, 1.2); lock(c.W(5, "but the numbers") - .05, .8)
music(c.W(5, "but the numbers") - .2, c.b, "dread", .8, a=.6, r=1.0)

# ---- 20. words from the future -------------------------------------------------------------------------------------
c = S["future"]
paper(c.a + .2, .8); music(c.a, c.L(2) - .2, "warm", .85, a=.8, r=.6); hit(c.W(0, "eighteen"), .45)
swell(c.W(1, "everybody") - .1, 1.2, .5)
music(c.L(2) - .1, c.W(2, "in eighteen twenty-two") - .1, "quest", .75, a=.5, r=.4)
for k in range(40):
    tick(c.W(2, "the words") + k * (c.W(2, "one thing") - c.W(2, "the words")) / 40, .6, -.6 + .03 * k)
clock(c.E(2) - .1, c.L(3) - .15, .9)
for k, w in enumerate(("stampeding", "grizzlies", "reliable", "financially", "improvised")):
    hit(c.W(3, w), .55 + .05 * k); note(c.W(3, w), [0, 2, 3, 5, 7][k], .6)
music(c.W(4, "an earlier version") - .1, c.W(4, "then i looked") - .15, "tension", .85, a=.5, r=.3); hit(c.W(4, "eighteen forty-seven"), .6)
whoosh(c.W(4, "then i looked"), 1.6, .9, .3); hit(c.W(4, "eighteen twenty-three"), .6)
music(c.W(4, "a first known") - .1, c.L(5) - .3, "wonder", .75, a=.5, r=.6)
for k in range(51):
    clack(c.W(5, "take fifty-one") + .1 + k * .034, .45, -.6 + .012 * k)
for w in ("most of them", "none has more"):
    clack(c.W(5, w), .9)
swell(c.W(5, "the letters have") - .1, 1.2, .8); hit(c.W(5, "the letters have"), .8)
music(c.W(5, "the letters have"), c.b, "dread", .75, a=.5, r=1.0)

# ---- 21. the record ------------------------------------------------------------------------------------------------
c = S["record"]
wind(c.a, c.L(2), 1.0); music(c.a + .1, c.L(2) - .3, "dark", .8, a=.8, r=.6); switch(c.W(1, "is from") - .1, .7)
fire(c.L(2) - .2, c.W(2, "but that was") - .1, 1.1); music(c.L(2) - .1, c.W(2, "but that was") - .2, "warm", .7, a=.6, r=.3)
hoofs(c.W(2, "but that was"), c.E(2) + .2, .8); music(c.W(2, "but that was"), c.E(2) + .1, "tension", .9, a=.5, r=.2)
music(c.L(4) - .1, c.L(5) - .3, "wonder", .85, a=.6, r=.6); fire(c.L(4) - .1, c.W(4, "two hundred"), .8); dig(c.W(4, "until the rush"), c.L(5) - .4, .7, .7)
pen(c.L(5) + .2, c.E(5) - .5, 1.0); wind(c.L(5) - .1, c.W(5, "a man writing in eighteen eighty") - .2, .8); hit(c.W(5, "a man writing in eighteen eighty") - .1, .7)
music(c.W(5, "a man writing in eighteen eighty") - .1, c.b, "dread", .8, a=.4, r=1.0)

# ---- 22. the hand --------------------------------------------------------------------------------------------------
c = S["voice"]
music(c.a + .2, c.L(2) - .2, "dark", .8, a=.8, r=.6)
for i, w in enumerate(("the. of", "of. which", "which. upon", "upon.")):
    note(c.W(1, w), [0, 2, 4, 7][i], .7)
music(c.L(2) - .1, c.L(4) - .5, "wonder", .95, a=.6, r=.8)
for k in range(27):
    tick(c.W(2, "fifty-four") + k * .06, .6, -.6 + .045 * k)
for k in range(24):
    tick(c.W(2, "i ran it") + k * .08, .6)
swell(c.W(3, "was the man"), 1.6, .7); hit(c.W(3, "was the man"), .6)
switch(c.L(4) - .3, .8); music(c.L(4) - .1, c.L(6) - .2, "tension", .7, a=.5, r=.6); pen(c.L(5) - .1, c.E(5), .9); hit(c.W(5, "weak") - .1, .6)
music(c.L(6) - .1, c.b, "dread", .75, a=.6, r=1.0); down(c.W(6, "but nothing"), 1.4, .6)

# ---- 23. what was on sale ------------------------------------------------------------------------------------------
c = S["market"]
night(c.a, c.L(1), .7); music(c.a, c.L(2) - .2, "quest", .85, a=.8, r=.6)
for w in ("in eighteen sixty-nine", "in eighteen seventy-three", "and in eighteen seventy-nine"):
    paper(c.W(1, w) - .1, .7); clack(c.W(1, w) + .2, .9)
fire(c.W(1, "the instructions") - .1, c.L(2) - .2, .9)
music(c.L(2) - .1, c.L(3) - .2, "warm", .75, a=.4, r=.5)
paper(c.L(3) - .1, .7); hit(c.W(3, "printed one as fact"), .55); wind(c.W(3, "silver, hidden") - .1, c.W(3, "in january") - .1, 1.0)
music(c.L(3) - .1, c.L(4) - .3, "tension", .8, a=.5, r=.5); paper(c.W(3, "in january"), .7); paper(c.W(3, "in may"), .9)
for i in range(7):
    clack(c.L(4) - .3 + i * .26, .9, -.3 + .1 * i)
hit(c.W(4, "the beale papers"), .7); music(c.L(4) - .2, c.L(5) - .1, "dark", .8, a=.3, r=.5)
music(c.L(5) - .1, c.W(5, "and left out") - .15, "dread", .85, a=.5, r=.1); pen(c.L(5) + .3, c.W(5, "but they did"), .8); switch(c.W(5, "and left out") - .05, 1.1)

# ---- 24. the board -------------------------------------------------------------------------------------------------
c = S["board"]
switch(c.a + .1, .9); music(c.a + .1, c.L(5) - .1, "quest", .85, a=.6, r=.4)
for i, w in ((1, "certain"), (2, "very strong"), (3, "moderate"), (3, "weak"), (4, "weak"), (5, "i can't decide")):
    paper(c.W(i, w) - .12, .25, .4); tack(c.W(i, w) + .12)       # the tag comes up, and the tack goes in
for i in (2, 3, 4):
    whoosh(c.L(i) + .3, 1.0, .5, -.4 + .25 * i)
music(c.L(5) - .1, c.b, "dark", .75, a=.5, r=1.0); switch(c.L(6) - .2, .7)

# ---- 25. the likeliest story ---------------------------------------------------------------------------------------
c = S["story"]
night(c.a, c.L(1) - .1, 1.0); music(c.a + .2, c.L(3) - .2, "dark", .95, a=1.2, r=.8)
pen(c.L(1) + .3, c.E(1), 1.1); keys(c.W(2, "and turns"), c.E(2) + .2, 11, .5)
music(c.L(3) - .1, c.L(4) - .3, "dread", .85, a=.5, r=.4)
pen(c.L(4), c.L(5) - .3, 1.0)
ts = abc_at(c, 5, "abcde")
alphabet(ts, "abcde", .95)
run([c.E(5) + .1 + i * .13 for i in range(12)], ABC[5:], .5)
music(c.L(6) - .2, c.E(6) + .2, "dark", .8, a=.4, r=.3)
night(c.L(7) - .2, c.L(8) - .3, 1.0); down(c.W(7, "never") - .05, 1.8, .9)
music(c.L(8) - .3, c.L(9) - .2, "wonder", .95, a=.8, r=.7); swell(c.W(8, "one page"), 1.3, .5)
for k in range(2):
    clack(c.W(9, "fifty cents") + .3 + k * .25, 1.3, .3)
clack(c.W(9, "for ten") + .3, 1.3, .3); music(c.L(9) - .1, c.b, "warm", .85, a=.5, r=1.0)

# ---- 26. what would change my mind ---------------------------------------------------------------------------------
c = S["mind"]
music(c.a + .1, c.L(1) - .1, "dread", .85, a=.8, r=.5)
for k in range(11):
    whoosh(c.W(1, "is two feet") - .2 + k * .62, .4, .8, .5 - .1 * k); shovel(c.W(1, "is two feet") + .12 + k * .62, .6, .5 - .1 * k)
wind(c.L(1) - .1, c.L(2) - .1, .8)
music(c.L(2) - .1, c.L(6) - .1, "theme", .95, a=.8, r=.4); pen(c.W(2, "i wrote down"), c.W(2, "and here's"), 1.0); lock(c.W(2, "and here's") - .5, .7)
paper(c.L(3) - .1, .7); note(c.L(3) + .6, 7, .6); paper(c.L(4) - .1, .7); paper(c.W(4, "two copies"), .6)
for k in range(16):
    tick(c.L(5) + k * .2, .6, -.6 + .07 * k)
hit(c.L(6) - .1, .5)

# ---- 27. it was there the whole time -------------------------------------------------------------------------------
c = S["end"]
night(c.a, c.L(1) - .1, 1.2); music(c.a + .2, c.L(2) - .3, "warm", .95, a=1.2, r=.8)
for w in ("the constitution", "shakespeare", "and the declaration"):
    paper(c.W(1, w) - .1, .5); clack(c.W(1, w), .7)
music(c.L(2) - .2, c.L(3) - .1, "tension", .85, a=.5, r=.4)
for k in range(28):
    tick(c.W(2, "they numbered it forward") + k * .105, .7, -.6 + .042 * k)
hit(c.W(2, "they had the right document"), .5); hit(c.W(2, "and they had"), .6)
night(c.L(3) - .1, c.L(4) - .2, .6); pen(c.L(3), c.L(4) - .4, .5)
swell(c.L(5) - .3, 1.8, .7)
ts = abc_at(c, 5, "abc")
alphabet(ts, "abc")
run([ts[2] + .5 + i * .05 for i in range(3, 17)], ABC[3:], .5)

# ---- 28. close -----------------------------------------------------------------------------------------------------
c = S["close"]
night(c.a, c.W(0, "but everything"), 1.0)
music(c.a + .2, c.L(1) - .5, "warm", .95, a=1.0, r=.6)
for k in range(12):
    paper(c.W(0, "but everything") - .1 + k * .16, .4, .8, -.6 + .1 * k)
hit(c.L(1) - .4, .8); music(c.L(1) - .4, c.b - 1.8, "theme", 1.5, a=.2, r=1.7)
