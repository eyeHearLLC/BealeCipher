"""Sound for the 2-minute version. score.py supplies every name used here; the times match shots_short.js."""
ABC = "abcdefghiijklmmno"


def abc_at(c, line, letters=ABC):
    x, out, k, ln = c.lines[line]["say"].lower(), [], -1, c.lines[line]
    for ch in letters:
        k = x.index(ch, k + 1)
        out.append(c.a + spoken_at(ln, k))
    return out


h, s, a, w, r, e = (Clock(k) for k in ("hook", "solve", "alpha", "why", "rest", "end"))
# hook
d1, d2, d3 = h.W(1, "dynamite") - .1, h.W(1, "bulldozer") - .25, h.W(1, "backhoe") - .25
music(0, d1 - .1, "dread", 1.1, a=.8, r=.3)
paper(h.L(1) - .4, .9); whoosh(h.W(1, "promises") - .5, .9)
wind(h.W(1, "people have") - .15, d1 + .05, .7, 1300); boom(d1 + .1); engine(d2, d3, 1.0, 21); engine(d3, h.L(2) - .3, 1.0, 29); clack(d3 + .3, 1.5)
music(h.L(2) - .2, h.b, "dread", 1.0, a=.6, r=1.5, start=2)
swell(h.b, 2.4, 1.0)
# solve
music(s.a, s.W(4, "gibberish") - .4, "quest", 1.0, a=.2, r=.5)
hit(s.a, .55)
for a0, b0, c0, i in ((s.L(1) + .1, s.W(1, "instituted") - .1, s.W(1, "letter i") - .1, 8), (s.L(2) - .35, s.W(2, "hold") - .05, s.W(2, "letter h") - .1, 7), (s.W(2, "twenty-four") - .25, s.W(2, "another") - .05, s.W(2, "letter a") - .1, 0)):
    whoosh(a0 + .15, max(.5, b0 - a0), 1.0, -.2); clack(b0, .9, .3); note(c0, i, .8)
t0 = s.L(3) - .1
keys(t0, t0 + 5.2, 26, .8); swell(t0 + .2, 1.2, .6)
g0 = s.W(4, "gibberish") - .55
keys(g0, g0 + 1.5, 22, .6); down(g0 + .1, 1.8, .9); swell(s.b, 1.9, 1.0)
# alpha: every letter is its own note
run([t - .02 for t in abc_at(a, 0)], ABC)
one, mid, why = a.W(1, "one in"), a.W(1, "so somebody") - .15, a.W(1, "why") - .1
music(a.L(1) - .3, mid + .1, "wonder", 1.25, a=.6, r=.5); whoosh(one - .4, 2.4, 1.0, hi=1500)
hit(mid, .9); music(mid + .1, a.b, "dark", .9, a=.4, r=1.4); down(why + .3, 1.6, .9)
# why
go, fix, so = w.W(0, "the easy way") - .2, w.W(1, "copy the mistakes"), w.W(1, "so it was") - .1
music(w.a, go, "dark", .8, a=.4, r=1.2, start=2); pen(w.a + .4, go, 1.2)
music(go, w.L(1) - .1, "quest", 1.0, a=.6, r=.8)
tm = [w.W(0, "starts with"), w.W(0, "one with b"), w.W(0, "one with c")]
tm += [tm[2] + .75 + (i - 3) * .27 for i in range(3, 17)]
run(tm, ABC, .5)
for i, t in enumerate(tm):
    whoosh(t + (.92 if i < 3 else .6), .7, .6, .2); tick(t + (1.72 if i < 3 else 1.4), 1.4, .4)
music(w.L(1) - .1, w.b, "tension", .9, a=.5, r=1.0)
run([fix + .27 + i * .075 for i in range(17)], ABC, .4)
for i in range(17):
    clack(fix + .1 + i * .075 + .17, .5, -.6 + .07 * i)
hit(so + .1, .8)
# rest
out, no, yr = r.W(0, "written out"), r.W(1, "nothing") - .05, r.W(2, "the first notice") - .15
music(r.a, no - .05, "tension", 1.0, a=.3, r=.08, start=1)
wind(r.a, r.L(1) - .3, .45, 1000); keys(r.a + .35, r.a + 3.4, 24, .55)
for i in range(30):
    clack(out + 1.0 + i * .06, .45, -.8 + .05 * i)
whoosh(r.L(1) - .4, 1.0, 1.3); wind(r.L(1) - .1, no, 1.3, 1500)
switch(no, 1.3)
lamp, y23 = r.W(2, "morriss") - .1, r.W(2, "eighteen twenty-three") - .1
music(r.L(2) - .2, r.b, "dread", 1.0, a=.5, r=.6, start=2); wind(r.L(2) - .15, yr + .2, .5, 1000); tick(r.W(2, "eighteen"), 1.2); tick(lamp, 1.4, .3)
for k in range(33):                                                 # the months go by, and stop at the year
    tick(yr + .5 + (y23 - .1 - yr - .5) * k / 33, .8, -.3)
hit(y23, .8)
swell(r.E(2) - .2, 1.6, .8); hit(r.E(2) - .15, 1.0)
# end
never, on = e.L(1) - .3, e.L(2) - .25
music(e.a, never, "warm", 1.0, a=.6, r=1.2)
keys(e.W(0, "one real"), e.W(0, "one real") + 2.4, 24, .45); keys(e.W(0, "more than") - .3, e.W(0, "more than") + 1.8, 22, .4)
night(never - .2, on + .2, 1.3); down(e.W(1, "never"), 1.6, .8)
hit(on, .9); music(on, e.b - 1.6, "theme", 1.6, a=.15, r=1.5)
