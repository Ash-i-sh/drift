"""The 52 weekly themes and the two weather looks, written into themes/<id>/theme.json.

    python build/weeks.py            write every theme of this list (raises the version of changed ones)
    python build/themes.py           then pack them for hosting

One letter is one colour, the same in every picture. To add a theme, add a T(...) line or write a folder by
hand, both work. Nothing in here needs to be known by the app."""
import json,sys
from pathlib import Path
sys.path.insert(0,str(Path(__file__).parent))
from dates import table
TONE=dict(R='#e5484d',r='#a82c3a',O='#ff9340',o='#cf6a22',Y='#ffd35c',y='#dd9f2c',G='#5fbf5a',g='#37803f',B='#5b9dff',b='#2f5fb8',P='#ff9dbd',p='#e8588a',V='#a78bfa',v='#6845b5',W='#ffffff',w='#cfd5e2',K='#2a2233',k='#5b566b',N='#a8703f',n='#6b432a',C='#63e0e8',c='#2597a8',T='#f0cf9c',t='#c99a60',L='#bdf08f',S='#ffe9c4',M='#ee4fa5',m='#a82a74',A='#b9c2cf')
art={}
def A(name,s,**own):
    rows=[r for r in s.strip('\n').split('\n')];w=max(map(len,rows));rows=[r.ljust(w,'.') for r in rows];used={c for r in rows for c in r}-{'.'};art[name]=dict(rows=rows,colors={c:own.get(c) or TONE[c] for c in sorted(used)})
def bulk(s):
    """Several pictures side by side in one block: the first line names them."""
    for part in s.strip('\n').split('\n\n'):
        rows=part.split('\n');names=rows[0].split();cols=[r.split() for r in rows[1:]]
        for j,n in enumerate(names):
            r=[c[j] for c in cols if len(c)>j and c[j]!='-'];assert len({len(a) for a in r})==1,(n,[len(a) for a in r]);A(n,'\n'.join(r))
# Pictures for trim, falling things and toys
bulk('''
rocket    star      heart     flake     gem       pixel  coin
...R...   ...Y...   .RR.RR.   ...W...   ..CCC..   MMMC   .YYYY.
..RRR..   ...Y...   RPRRRRR   .W.W.W.   .CWCCc.   MWCC   YYWWYy
..WWW..   .YYYYY.   RPRRRRR   ..WWW..   CWCCCcc   MCCV   YWYYYy
..WBW..   YYWYYYY   RRRRRRr   WWWWWWW   CCCCccc   CCVV   YWYYYy
..WWW..   .YYYYY.   .RRRRr.   ..WWW..   .CCccc.   -      YYYYyy
..WWW..   .YY.YY.   ..RRr..   .W.W.W.   ..Ccc..   -      .yyyy.
.RRWRR.   YY...YY   ...r...   ...W...   ...c...   -      -
RR.W.RR   -         -         -         -         -      -
...Y...   -         -         -         -         -      -

lantern     envelope  dumpling   petal   blossom     tulip    tulipy
...YYY...   RRRRRRR   ....G....  .PP..   ...PPP...   R.R.R    Y.Y.Y
..RRRRR..   RRYYYRR   ...GgG...  PWPP.   .P.PPP.P.   RRRRR    YYYYY
.RRYRYRR.   RYYRYYR   ..GTTTG..  PPPp.   PPPPpPPPP   RRRRR    YYYYY
RRRYRYRRR   RYRRRYR   ..GTTTG..  .PPpp   PPPpYpPPP   RRRRr    YYYYy
RRRYRYRRR   RYYRYYR   .GTTGTTG.  ..pp.   PPpYYYpPP   .RRr.    .YYy.
.RRYRYRR.   RRYYYRR   .GTGGGTG.  -       PPPpYpPPP   ..G..    ..G..
..RRRRR..   RRRRRRR   GGGgGgGGG  -       .P.PpP.P.   G.G.G    G.G.G
...YYY...   rrrrrrr   .ggg.ggg.  -       ...PPP...   GGGGG    GGGGG
....R....   -         -          -       -           ..G..    ..G..
...R.R...   -         -          -       -           ..G..    ..G..

kite       cane    pot         leafg    clover     apple     hyacinth
....V....  .GG.    ..GGGGG..   ..GGg    ..G.G..    ...n...   ..V..
...VVM...  GGG.    ...WWW...   .GGGg    .GGGGG.    ..nGG..   .VMV.
..VVVMM..  ..N.    .tttttt..   GGLGg    GGGLGGG    .RRRRR.   VVVMV
.VVVVMMM.  ..T.    oOYOYOYOo   GLGGg    .GLGLG.    RRWRRRR   .VMV.
VVVVVMMMM  ..N.    OOOOOOOOO   gGgg.    GGGLGGG    RWRRRRr   VMVVV
YYYYYOOOO  ..T.    OYOYOYOYO   g....    .GGGGG.    RRRRRRr   .VVV.
.YYYYOOO.  ..N.    .OOOOOOO.   -        ...g...    .RRRRr.   ..G..
..YYYOO..  ..T.    ..ooooo..   -        ..g....    ..R.r..   G.G.G
...YYO...  ..N.    -           -        -          -         GGGGG
....Y....  ..T.    -           -        -          -         ..G..
....K....  -       -           -        -          -         -
...K.....  -       -           -        -          -         -
....K....  -       -           -        -          -         -

mask         balloon    maraca    feather  drop     tree          paper
.V.......V.  ..MMM..    ..YYY..   ...C.    ..C..    ....GGG....   WWWWW.
VVVVVVVVVVV  .MWMMM.    .YRYRY.   ..CCB    ..C..    ..GGGLGGG..   WkkkWW
VYKKVYVKKYV  MWMMMMM    .YYRYY.   .CCBB    .CCC.    .GGLGGGGGG.   WWWWWW
VKKKKYKKKKV  MMMMMMm    .YRYRY.   CCPBb    CWCCC    GGGGGGLGGGG   WkkkkW
VYKKYVYKKYV  .MMMmm.    ..YYY..   CPBBb    CWCCc    GGLGGGGGGLG   WWWWWW
.VVVV.VVVV.  ..Mmm..    ...N...   CPBb.    .CCc.    .GGGGNGGGG.   WkkWWW
..VV...VV..  ...m...    ...N...   .WB..    ..c..    ....NNN....   WWWWWW
-            ...w...    ...N...   ..W..    -        .....N.....   -
-            -          ...N...   ...W.    -        ..OOOOOOO..   -
-            -          -         -        -        ...OOOOO...   -
-            -          -         -        -        ...ooooo...   -

plane        carp              mill         lotus         bamboo
W..........  .RRRRRRRR.....R.  .WW..rr..    .....P.....   ......G
WWW........  RRWRWRWRRRR..RR.  .WWW.rrr.    ...P.P.P...   ...GGG.
.WWWWW.....  RWKWRWRWRRRRRRR.  ..WWWrr..    ..PPPYPPP..   .GGG...
.wWWWWWWW..  RRWRWRWRRRRRRRR.  rr.WKr.WW    .PPpYYYpPP.   GGG....
..wwwWWWWWW  rrRRRRRRRRR..RR.  rrrWWWWWW    PPpYYWYYpPP   .G.GG..
..wwwwww...  .rrrrrrrr.....r.  .rr..WWW.    .PPpppppPP.   ..G..G.
.ww........  -                 .r...WW..    gGGGGGGGGGg   .G.....
-            -                 -            .ggGGGGGgg.   G......

moonlamp   seed     daisy      crab        beach      shell    tag
..YYY...   W.W.W    ...W...    W.......W   ..RRWW..   ..PPP..  .N.
.YYW....   .WWW.    .W.W.W.    R.RRRRR.R   .RRRWWW.   .PWPWP.  MMM
YYW.....   W.W.W    ..YYY..    RRRKRKRRR   RRRRWWBB   PPWPWPP  MWM
YY......   ..w..    WWYYYWW    .RRRRRRR.   YRRWWBBB   PPWPWPP  MMM
YYW.....   ..w..    ..YYY..    R.R...R.R   YYYWBBBB   .PPPPP.  MWM
.YYW....   ..w..    .W.W.W.    -           YYYGGGBB   ..p.p..  MMM
..YYY...   ..n..    ...W...    -           .YYGGGG.   -        MWM
-          -        -          -           ..YGGG..   -        MMM

tagy  tagb  airship       jelly       bubble   fish       yarn
.N.   .N.   ..RRWWRR..    ..VVVVV..   .CCC.    O....OO.   ..PPPP..
YYY   CCC   .RRRWWRRR.    .VVWVVVV.   CW..C    OO.OOOOO   .PpPPpP.
YWY   CWC   RRRWWWWRRR    VVWVVVVVV   C...C    .OOWOOKO   PPPppPPP
YYY   CCC   RRRWWWWRRR    VVVVVVVVV   C...C    .OOOWOOO   pPPPPPPp
YWY   CWC   .RRWWWWRR.    VMVMVMVMV   .CCC.    OO.OOOOO   PppPPppP
YYY   CCC   ..RRWWRR..    .V..V..V.   -        O....OO.   PPPppPPP
YWY   CWC   ...k..k...    V..V..V..   -        -          .PPPPPp.
YYY   CCC   ...NNNN...    .V..V..V.   -        -          ..PPpp..
-     -     ...NNNN...    V.....V..   -        -          -

comet           bead        tomato     rangoli               modak
..........YY..  ..ORO..     ..g.g..    .....OOOOO.....       ....T....
......YYYYYYY.  .OMYMO.     .RGGGR.    ...OOYYYYYOO...       ...TST...
.OOOYYYWWWWYYY  RMYWYMR     RWRRRRR    ..OYYMMMMMYYO..       ..TSTST..
OOOOYYYWWWWYYY  OYWYWYO     RRRRRRr    .OYMMWWWWWMMYO.       .TSTSTST.
...OOOYYYYYYY.  RMYWYMR     RRRRRRr    OYMWWGGGGGWWMYO       TSTSTSTST
......OOYYYY..  .OMYMO.     .RRRRr.    OYMWGGYYYGGWMYO       TSTSTSTST
-               ..ORO..     -          OYMWWGGGGGWWMYO       .ttttttt.
-               -           -          .OYMMWWWWWMMYO.       -
-               -           -          ..OYYMMMMMYYO..       -
-               -           -          ...OOYYYYYOO...       -
-               -           -          .....OOOOO.....       -

eraser           pencil  mooncake   fullmoon    maple      mapler
BBBBBBWWWWWPPPP  ..K..   ..tttt..   ..SSSSS..   ...O...    ...R...
BBBBBBWWWWWPPPP  .TTT.   .tTTTTt.   .SSSSYSS.   .O.O.O.    .R.R.R.
BBBBBBWWWWWPPPp  .YYY.   tTtTTtTt   SSYSSSSSS   OOOOOOO    RRRRRRR
bbbbbbwwwwwpppp  .YYY.   tTTttTTt   SSSSSSSYS   .OOyOO.    .RRrRR.
-                .YYY.   tTTttTTt   SYSSYSSSS   OOOyOOO    RRRrRRR
-                .YYY.   tTtTTtTt   SSSSSSSSS   ..OyO..    ..RrR..
-                .YYY.   .tTTTTt.   .SSYSSSS.   ...y...    ...r...
-                .PPP.   ..tttt..   ..SSSSS..   ...y...    ...r...

acorn     pretzel       stick2  mirrorw   target      arrow          torch
...n...   .NN...NN.     Y       ..VVV..   ..RRRRR..   .........OY..  ..Y..
.nnnnn.   N..N.N..N     M       .VYWYV.   .RWWWWWR.   NNNNNNNNNOYYY  .YOY.
nnNnNnn   N..NNN..N     Y       VYWCWYV   RWRRRRRWR   .........OY..  YOROY
nnnnnnn   .N.N.N.N.     M       VWCWCWV   RWRWWWRWR   -              .ORO.
.TTTTt.   .N..N..N.     Y       VYWCWYV   RWRWRWRWR   -              .NNN.
.TTTTt.   ..NNNNN..     M       .VYWYV.   RWRWWWRWR   -              ..N..
..TTt..   -             Y       ..VVV..   RWRRRRRWR   -              ..N..
...t...   -             M       -         .RWWWWWR.   -              ..N..
-         -             Y       -         ..RRRRR..   -              -

pumpkin       candy       banner        ghosty     skull      diya          sky
.....g.....   O...OOO.O   MMMMMMMMMMM   ..WWW..    .WWWWW.    .....Y.....   .OOOOO.
....gG.....   OOOOWWOOO   MM.MMMMM.MM   .WWWWW.    WWWWWWW    ....YWY....   OOYYYOO
..OOOOOOO..   .OOWOOWO.   MMMM.M.MMMM   .WKWKW.    WKKWKKW    ....YOY....   OYYWYYO
.OOoOOOoOO.   OOOWWOOOO   MMMMM.MMMMM   WWWWWWW    WKKWKKW    .....O.....   OYWWWYO
OOOoOOOoOOO   O.OOO...O   MM.M.M.M.MM   WWWWWWW    WWMKMWW    TN.......NT   OYYWYYO
OOoOOOOOoOO   -           M.M.M.M.M.M   WWWWWWW    .WKWKW.    NTOOOOOOOTN   OOYYYOO
OOOoOOOoOOO   -           .M.M.M.M.M.   W.W.W.W    ..WWW..    .NNTNTNTNN.   .OOOOO.
.OOoOOOoOO.   -           -             -          -          ..nnnnnnn..   ..yyy..
..ooooooo..   -           -             -          -          -             -

pie             corn     icicle  cookie     gumdrop    mallow    mug
....NNNNNN....  ..Y..    AAAAA   ..NNN..    ..MMM..    .WWWWW.   .WW.WW.WW..
..NNTTNTTTNN..  .YyY.    WCCCA   .NKNKN.    .MWMMM.    WWWWWWw   RRRRRRRRR..
.NTTNTTTTNTTN.  .YYy.    WCCA.   .NNRNN.    MMMMMMM    WKWWKWw   RRRRRRRRRRR
NTTTTTNTTTTTTN  .yYY.    .WCA.   NNWWWNN    MMMMMMM    WWKKWWw   RRRWWWRRR.R
TRRRRRRRRRRRRT  GGYyG    .WCA.   .NNWNN.    MMMMMMm    WWWWWWw   RRRWWWRRR.R
.TTTTTTTTTTTT.  .GYG.    .WC..   .NNNNN.    -          .wwwww.   RRRRRRRRRRR
..tttttttttt..  .GGG.    ..C..   .NN.NN.    -          -         .RRRRRRR...
-               -        ..C..   -          -          -         .rrrrrrr...

disco       flute   board            palm        fanous     star3    mitten
..AAWWA..   Y.Y.Y   ..WWWWWWWWWWWW.  .GG.GG.    ...Y...    ..Y..    .RRR...
.AVAWWCA.   .Y.Y.   WWRRWWRRWWRRWWW  GG.G.GG    ..YYY..    YYYYY    RRRRR.R
AWAVAACAA   YYYYY   .WWWWWWWWWWWWW.  .GGGGG.    .YCYCY.    .YWY.    RRRRRRR
AAWACAAVA   YWYYY   -                G.GNG.G    .CYCYC.    YY.YY    RRRRRR.
ACAAWAVAA   .YYY.   -                ...N...    .YCWCY.    -        .RRRR..
AAVACAAWA   ..Y..   -                ..N....    .CYCYC.    -        WWWWWW.
.ACAAVAA.   ..Y..   -                ..N....    ..YYY..    -        .wwww..
..AWAAC..   .YYY.   -                .TTTTT.    ..Y.Y..    -        -

bear             cupid           flagr   flagb   flagw   sparkb
..WW.....WW..    .........P....  RRRRR   BBBBB   WWWWW   ..C..
..WWWWWWWWW..    PP.......PPP..  RRRRR   BBBBB   WWWWW   .CWC.
..WCWWWWWCW..    NNNNNNNNNPPPP.  .RRR.   .BBB.   .WWW.   CWWWC
..WWWKKKWWW..    PP.......PPP..  .RRR.   .BBB.   .WWW.   .CWC.
.CWWWWWWWWWC.    .........P....  ..R..   ..B..   ..W..   ..C..
CWWWWWWWWWWWC    -               -       -       -       -
CWWCWWWWWCWWC    -               -       -       -       -
CWWCWWWWWCWWC    -               -       -       -       -
.CWWWWWWWWWC.    -               -       -       -       -
.CCCCCCCCCCC.    -               -       -       -       -
''')
art['petalm']=dict(rows=art['petal']['rows'],colors=dict(P='#ffab2e',W='#ffe0a0',p='#e07a18'));art['petalr']=dict(rows=art['petal']['rows'],colors=dict(P='#f0616d',W='#ffc9c9',p='#c23a4a'));art['bannert']=dict(rows=art['banner']['rows'],colors=dict(M='#2cc4c0'));art['bannero']=dict(rows=art['banner']['rows'],colors=dict(M='#ff9340'));A('sparkler','.Y.\nYWY\n.Y.\n.A.\n.A.\n.A.\n.A.\n.A.');art['dot']=dict(rows=['.W.','WWW','.W.'],colors=dict(W='#ffffff'))
for n,c in (('gumb','#63c7ff'),('gumy','#ffd35c')):art[n]=dict(rows=art['gumdrop']['rows'],colors=dict(M=c,W='#ffffff',m=c))
# Clothes. Hats sit on the head, the others are centred on the eyes or under the chin.
wardrobe={}
def H(name,s,part='hat',sink=0,dx=0,**own):
    A('_',s,**own);a=art.pop('_');w,h=len(a['rows'][0]),len(a['rows']);wardrobe[name]=(part,dict(x=round(10-w/2)+dx,y={'hat':3-h+sink,'face':7-h//3+sink,'neck':12+sink}[part],**a))
H('party','''
......W.....
.....WMW....
.....MMB....
....BMMMM...
....MMBMM...
...MMMMMBM..
...BMMBMMM..
..WWWWWWWWW.''')
H('knit','''
......WW......
......WW......
....RRRRRR....
..RRWRRWRRWR..
.RWRRWRRWRRRR.
.RRRRRRRRRRRR.
WWwWWwWWwWWwWW''')
H('scarf','''
RRRWRRRWRRRWRR
RRRWRRRWRRRWRR
.........RRW..
.........RRW..''','neck')
H('turban','''
........Y.....
...OOOOYWYO...
.OOOoOOOYOOOO.
OOoOOOoOOOoOOO
OoOOOoOOOoOOOO
YYYYYYYYYYYYYY''')
H('garland','''
OY.OY....OY.OY
YOYOYOOOOYOYOY
..OYOYRRYOYO..
.....YOOY.....''','neck')
H('muffs','''
...BBBBBBBBBBBB...
..B............B..
.CC............CC.
CCCC..........CCCC
CCCC..........CCCC
.CC............CC.''',sink=6)
H('lucky','''
......RR......
.....YYYY.....
...KKRRRRKK...
..KRRYRRYRRK..
..KRRRYYRRRK..
.YYYYYYYYYYYY.''')
H('goggles','''
OOOOOOOOOOOOOOOO
.CCCCCCCCCCCCCC.
.CWWCCCCCCWWCCC.
.CWCCCCCCCWCCCC.
OOOOOOOOOOOOOOOO''','face')
H('hearts','''
.RR.RR....RR.RR.
.RRRRR....RRRRR.
..RRR......RRR..
...R........R...
...w........w...
..PPPPPPPPPPPP..''')
H('plumes','''
...C..M..Y..G...
..CC.MMM.YY.GG..
.CCCMMMMMYYYGGG.
.CCBMMmMMYyYGGg.
..CBMMmMMYyYGg..
..YYYYWYYWYYYY..
..YMYYMYYMYYMY..''')
H('tricorne','''
....vvvvvv....
..vvvVVVVvvv..
YvvvvvvvvvvvvY
.YYvvvvvvvvYY.
...YYYYYYYY...''')
H('splash','''
.MM..........CC.
MMMM.........CCC
.MM...........C.
................
.YY..........GG.
YYY.........GGGG
.Y...........GG.''','face',sink=1)
H('lucktop','''
...gggggggg...
...GGGGGGGG...
...GGGGGGGG...
...KKKYYKKK...
...GGGYYGGG...
gGGGGGGGGGGGGg''')
H('crownfl','''
.P..W..Y..W..P.
PYPWYWYOYWYWPYP
GPGGWGGYGGWGGPG
.GGGGGGGGGGGGG.''',sink=1)
H('sakura','''
..PP.......PP..
.PPYP.....PYPP.
..PPgGGGGGgPP..''',sink=1)
H('glass3','''
WWWWWWWWWWWWWWWW
WRRRRRWWWWCCCCCW
.RRRRRW..WCCCCC.
.RRRRR....CCCCC.''','face')
H('lei','''
MW.YW....MW.YW
WYWMWYWMWYWMWY
..YWMWYWMWYW..''','neck')
H('reading','''
KKKKKK....KKKKKK
KWWWWKKKKKKWWWWK
KWWWWK....KWWWWK
KKKKKK....KKKKKK''','face')
H('paperhat','''
.......W.......
......WWw......
.....WWWww.....
....WWWRwww....
...WWWWRwwww...
.WWWWWWRwwwwww.
WWWWWWWRwwwwwww''')
H('cap','''
..W........W..
.WWW.WWWW.WWW.
.WWWWWWWWWWWW.
..WwWWWWWWwW..
...WWWWWWWW...''')
H('lotuscap','''
......P......
...P.PPP.P...
..PPPpYpPPP..
.PPpYYWYYpPP.
..GGGGGGGGG..''',sink=1)
H('visor','''
...MMMMMMMMMM...
..MMMMMMMMMMMM..
.CCCCCCCCCCCCCC.
CCCWCCCCCCCCCCCC''',sink=1)
H('straw','''
......TT......
....TTTTTT....
..TTtTTtTTtT..
.TTTTTTTTTTTT.
TtTTtTTtTTtTTt''')
H('rainbow','''
RRRRRRRRRRRRRR
OOOOOOOOOOOOOO
YYYYYYYYYYYYYY
GGGGGGGGGGGGGG
BBBBBBBBBBBBBB''',sink=2)
H('starscarf','''
bbbYbbbbbbYbbb
bYbbbbYbbbbbbb
.........bbYb.
.........Yb...''','neck')
H('shades','''
KKKKKKKKKKKKKKKK
.KOOOOKKKKOOOOK.
.KoOOOK..KoOOOK.
..KKKK....KKKK..''','face')
H('band','''
WWWWWWRRWWWWWWW.
WWWWWWRRWWWWWWWW
..............WW
..............W.''',sink=3)
H('beret','''
.....b........
..BBBBBBBBBB..
.BBBBBBBBBBBB.
BBBBBBBBBBBBB.
..bbbbbbbbbb..''',dx=-1)
H('snorkel','''
...............Y
...............Y
CCCCCCCCCCCCCC.Y
CWWCCCCCCCWWCC.Y
CWCCCCCCCCWCCC.Y
.CCCCCKKCCCCC..Y''','face')
H('cathat','''
.PP........PP.
PMMP......PMMP
PMMPPPPPPPPMMP
.PPPPPPPPPPPP.''',sink=1)
H('antenna','''
..Y........Y..
.YWY......YWY.
..Y........Y..
...k......k...
...bbbbbbbb...''',sink=1)
H('bracelet','''
ROYORMYMROYORM
..OY.WMYMW.YO.
.....ROYOR....''','neck')
H('swim','''
BBBBBBBBBBBBBBBB
.CCCCCBBBBCCCCC.
.CWCCCB..BCWCCC.
..BBBB....BBBB..''','face')
H('pheta','''
..........O...
...OOOOO.OOO..
.OOYOOYOOOOOO.
OOYOOYOOYOOYOO
OYOOYOOYOOYOOO
.RRRRRRRRRRRR.''')
H('grad','''
......KKK......
...KKKKKKKKK...
KKKKKKKYKKKKKKK
...KKKKYKKKK...
...KKKKYKKKK.Y.
...kkkkkkkkk.Y.''',dx=1)
H('moonband','''
....YYY.......
...YYW........
...YW.........
...YYW........
....YYY.......
..VVVVVVVVVV..''',dx=1)
H('leafscarf','''
OOOyOOOyOOOyOO
ROROROROROROROR
.........OyO..
.........ROR..''','neck')
H('felt','''
.........RR...
.....gggRW....
...gGGGGGGg...
...GGGGGGGG...
...YYYYYYYY...
gGGGGGGGGGGGGg''')
H('dupatta','''
....MMMMMM....
..MMYMMMMYMM..
.MYMMMYYMMMYM.
MMMMYMMMMYMMMM
YCYCYCYCYCYCYC''')
H('archer','''
......Y......
..Y..YRY..Y..
..YY.YYY.YY..
..YYYYYYYYY..
..YRYYCYYRY..''')
H('pumpcap','''
......gg......
.....gG.......
...OOoOOoOO...
..OOoOOOOoOO..
..OoOOOOOOoO..''')
H('witch','''
.......vv......
......vv.......
.....vvvv......
.....vvvvv.....
....vvvvvv.....
....OOYYOO.....
vvvvvvvvvvvvvvv''')
H('marigold','''
..OO..MM..OO..
.OYYOMMMMOYYO.
OOYYOMYYMOYYOO
.OOOOMMMMOOOO.
...GGGGGGGG...''',sink=1)
H('festive','''
.......Y......
......YRY.....
...MMMMYMMMM..
.MMYMMMMMMYMM.
MMMMMYMMYMMMMM
YYYYYYYYYYYYYY''')
H('whitefl','''
..WW...WW...WW..
.WYYW.WYYW.WYYW.
..WWGGGWWGGGWW..''',sink=1)
H('cosy','''
NTNTNTNTNTNTNT
TNTNTNTNTNTNTN
.........NTN..
.........TNT..''','neck')
H('candyhat','''
......W.......
.....RRW......
....WRRWW.....
....RWWRR.....
...RRWWRRW....
...WWRRWWR....
.WWWWWWWWWWW..''')
H('pompom','''
.....TTT.....
....TWWWT....
...nNNNNNn...
..NNTNNTNNN..
.NTNNTNNTNNN.
.WWWWWWWWWWW.''')
H('santa','''
....RRRR....
..RRRRRRRR..
.RRRRRRRRrWW
RRRRRRRRR.WW
WWWWWWWWWWW.
wwwwwwwwwww.''')
H('glam','''
..Y........Y..
YYYYY....YYYYY
YKKKYYYYYYKKKY
.YYYY....YYYY.
..Y........Y..''','face')
H('souwester','''
....YYYYYY....
..YYYYYYYYYY..
..YYYYYYYYYY..
.yyyyyyyyyyyy.
YYYYYYYYYYYYYYY''')
H('detective','''
.....TTTT.....
...TtTTtTTt...
..TTtTTtTTtT..
..tttttttttt..
TTTT......TTTT''',sink=1)
H('chef','''
..WWW.WWW.WW..
.WWWWWWWWWWWW.
.WWWWWWWWWWWW.
..WWWWWWWWWW..
...wWWwWWwW...
...WWWWWWWW...''')
H('crown','''
.Y....YY....Y.
.YY..YYYY..YY.
.YYYYYYYYYYYY.
.YRYYYCCYYYRY.
.yyyyyyyyyyyy.''')
H('explorer','''
....TTTTTT....
...TTTTTTTT...
...TTTTTTTT...
...nnnnnnnn...
TTTTTTTTTTTTTT''')
H('sport','''
BBBBBBBBBBBBBBBB
WWWWWWWWWWWWWWWW''',sink=3)
H('bowtie','''
RR....RR
RRRrrRRR
RRRrrRRR
RR....RR''','neck',sink=1)
H('wizard','''
........V....
.......VV....
......VVV....
.....VVYVV...
....VVVVVVV..
...VYVVVVVV..
.vvvvvvvvvvvv''')
def wear(*names):return {p:a for p,a in (wardrobe[n] for n in names)}
year=table();themes=[]
def T(week,id,name,about,colors,outfit,trim,fall,toy,**k):
    """week, names, (back, accent, glow), clothes, (pictures or shape, colours, size), (pictures, look), toy."""
    back,accent,glow=colors;text,muted=k.pop('ink',('#f8f7f5','#aeb0ba'));use=set();d=dict(id=id,name=name,version=k.pop('version',1),about=about,week=week)
    for a in ('on','regions','guest','from','to','hourly','when','stars','moments'):
        if a in k:d[a]=k.pop(a)
    if 'moves' in k:d['dates']=[v.isoformat() for v in year[k.pop('moves')]]
    d['colors']=dict(back=back,text=text,muted=muted,accent=accent,glow=glow)
    if trim:
        pics,tones,size=trim;d['hang']=dict(shape=pics if isinstance(pics,str) else 'picture',colors=tones,gap=k.pop('gap',30),length=k.pop('length',5),size=size,cable=k.pop('cable','#55503f'),twinkle=k.pop('twinkle',True))
        if not isinstance(pics,str):d['hang']['images']=pics;use|=set(pics)
    if fall:
        pics,more=fall;d['fall']=dict(images=pics,**{**dict(count=20,size=[5,11],speed=[14,32],sway=10,spin=40,alpha=.5),**more});use|=set(pics)
    if toy:d['toy']=toy;use|={toy[a] for a in ('item','with') if a in toy}
    d['burst']=dict(colors=k.pop('burst',trim[1] if trim else [accent,'#ffffff']),count=80)
    if 'say' in k:d['moments']=[dict(on='day',at='08:00',title=k['say'][0],body=k.pop('say')[1],burst=True)]
    if outfit:d['outfit']=wear(*outfit)
    d['art']={a:art[a] for a in sorted(use) if a in art};assert not k,(id,k);themes.append(d)
gold=['#ffd35c','#ffffff','#ff9340'];IN=['IN','NP','MU','FJ','LK','SG','MY','TT','GY'];CN=['CN','TW','HK','MO','SG','MY','VN','KR'];
T(1,'new-year','New Year','Fresh start, fireworks over the dock.',('#060608','#ffd27a','#7a5a1c'),['party'],('star',['#ffd27a','#ffffff','#f0b94a','#cfd6e6'],6),(['star3'],dict(size=[4,9],spin=60)),dict(do='rocket',item='rocket',colors=['#ffd35c','#5b9dff','#ff7d8e','#ffffff']),gap=34,on='01-01',burst=['#ffd27a','#4c6fff','#ff7d8e','#ffffff','#5fdcb0'],say=('Happy New Year','May it be a kind one.'))
T(2,'cabin','Cozy Winter Cabin','Knitwear on, snowballs ready.',('#0d0908','#ff8a70','#6b3320'),['knit','scarf'],(['mitten'],['#e5484d','#ffd35c'],8),(['flake'],dict(count=24)),dict(do='toss',item='flake',colors=['#ffffff','#e4f0ff','#cfe3f8'],count=6,size=1.2),gap=38)
T(3,'pongal','Pongal and Makar Sankranti','Harvest week, kites in the sky.',('#120a04','#ffb545','#8a4510'),['turban','garland'],(['cane','pot','leafg'],['#ffb545','#5fbf5a'],8),(['petalm'],dict()),dict(do='rise',item='kite',colors=['#ffd35c','#a78bfa','#ee4fa5'],count=6,size=.9),on='01-14',regions=IN,say=('Happy Pongal','May the pot boil over with good things.'))
T(4,'aurora','Arctic Aurora','Northern lights come out of the notch.',('#040c10','#6ff0c0','#12806a'),['muffs'],(['sparkb'],['#63e0e8','#6ff0c0'],6),(['dot'],dict(size=[2,4],alpha=.7)),dict(do='ribbon',aurora=True,item='sparkb',colors=['#3df0a0','#42e8c8','#4ac6f0','#8f8bfa','#c07bf0']),stars=18)
T(5,'lunar-new-year','Lunar New Year','Red lanterns and lucky envelopes for the new year.',('#150405','#ffcb47','#8f1a1a'),['lucky'],(['lantern'],['#e5484d','#ffcb47'],10),(['petalr'],dict()),dict(do='catch',item='envelope',colors=['#ffcb47','#e5484d'],count=4),moves='lunar',regions=CN,version=2,guest='moko',gap=44,cable='#8f2a2a',say=('Happy Lunar New Year','Luck, health and good company.'))
T(6,'snow-festival','Snow Festival','Chip by chip a snow bear appears.',('#070c14','#9fdcff','#2a5b8a'),['goggles'],(['icicle','flake'],['#cfeaff','#9fdcff'],7),(['flake'],dict(count=28)),dict(do='build',item='bear',colors=['#ffffff','#bfe3ff'],size=1.5),regions=['JP'])
T(7,'valentine',"Valentine's Day",'Cupid darts after drifting hearts.',('#14070d','#ff8fb0','#8a2348'),['hearts'],(['heart'],['#ff6f91','#ffb0c8'],7),(['heart'],dict(size=[5,10],spin=20)),dict(do='shoot',item='heart',**{'with':'cupid'},colors=['#ff6f91','#ffffff','#ffc2d4'],count=5,size=1.1),on='02-14',say=("Happy Valentine's Day",'Tell somebody they matter.'))
T(8,'carnival','Carnival','Feathers, confetti and a samba on the dock.',('#0a0712','#ffcf4a','#7a1f78'),['plumes'],(['feather','maraca'],['#63e0e8','#ee4fa5','#ffd35c'],8),([],dict(colors=['#ee4fa5','#ffd35c','#63e0e8','#5fbf5a'],size=[3,6],count=30,spin=180)),dict(do='dance',item='maraca',colors=['#ee4fa5','#ffd35c','#63e0e8','#5fbf5a'],count=14),moves='carnival',regions=['BR','PT','ES','TT'],gap=34)
T(9,'masquerade','Venice Masquerade','Ornate masks float down to be tried on.',('#0b0614','#e8c56a','#4b2580'),['tricorne'],(['mask'],['#a78bfa','#ffd35c'],9),([],dict(colors=['#e8c56a','#a78bfa'],size=[2,5],count=18)),dict(do='catch',item='mask',wear=True,colors=['#a78bfa','#ffd35c'],count=3,size=.8),regions=['IT'],gap=42)
T(10,'holi','Holi','Colour everywhere, and it fades by itself.',('#0c070f','#ff7ac6','#7a1f70'),['splash'],('ball',['#ee4fa5','#ffd35c','#63e0e8','#5fbf5a'],6),([],dict(colors=['#ee4fa5','#ffd35c','#63e0e8','#5fbf5a'],size=[3,8],count=30,alpha=.6)),dict(do='toss',item='balloon',mix=True,colors=['#ee4fa5','#ffd35c','#33cfe0','#6fd35a','#ff8a3d'],count=8),moves='holi',regions=IN,gap=24,say=('Happy Holi','Play with colour today.'))
T(11,'st-patrick',"St. Patrick's Day",'A rainbow slide with coins at the end.',('#04100a','#62d982','#136b3a'),['lucktop'],(['clover'],['#5fbf5a','#bdf08f'],7),(['clover'],dict(size=[6,11])),dict(do='ribbon',item='coin',colors=['#ff6b6b','#ffa94d','#ffd35c','#69db7c','#5fb3ff','#b197fc']),on='03-17',regions=['IE','US','CA','AU'])
T(12,'spring','Spring and Nowruz','Seeds go in, hyacinths come up.',('#071008','#a6e36f','#2f6b2c'),['crownfl'],(['apple','leafg'],['#e5484d','#5fbf5a'],7),(['petal'],dict(count=16)),dict(do='grow',item='hyacinth',**{'with':'tulip'},colors=['#a78bfa','#ff9dbd','#ffffff'],count=5),on='03-20',regions=['IR','AF','AZ','KZ','TJ','UZ','TR'])
T(13,'blossom','Cherry Blossom','Cherry petals drift past Fern.',('#150a10','#ffb3cb','#8a3a58'),['sakura'],(['blossom'],['#ff9dbd','#ffd3e0'],8),(['petal'],dict(count=32,sway=18,size=[6,11])),dict(do='catch',item='petal',colors=['#ffb3cb','#ffffff'],count=5,size=1.1),version=2,guest='fern',regions=['JP','KR'])
T(14,'glitch','Glitch Week','Gravity gives up for a moment.',('#08060e','#39f3ff','#5a1f8a'),['glass3'],(['pixel'],['#ee4fa5','#63e0e8'],5),([],dict(colors=['#ee4fa5','#63e0e8'],size=[2,5],speed=[30,90],sway=0,count=18)),dict(do='flip',item='pixel',colors=['#ff4fd8','#39f3ff','#ffffff']),gap=22)
T(15,'songkran','Songkran','Water week. Nobody stays dry.',('#04101a','#66d4ff','#105c8a'),['lei'],(['drop','blossom'],['#63e0e8','#ffffff'],7),(['drop'],dict(size=[4,8],speed=[30,60],spin=0)),dict(do='shoot',item='drop',**{'with':'sparkb'},colors=['#9fe8ff','#ffffff','#4ab8e8'],trail=['#9fe8ff','#ffffff'],count=6,size=1.2,low=True),on='04-13',regions=['TH','LA','KH','MM'],say=('Happy Songkran','Keep the phone in a bag today.'))
T(16,'earth-day','Earth Day','Old paper turns into small trees.',('#060f08','#8fd873','#245c2c'),['crownfl'],(['leafg'],['#5fbf5a','#bdf08f'],7),(['paper','leafg'],dict(count=14)),dict(do='grow',item='tree',colors=['#8fd873','#ffffff'],water='#9ad7ff',count=3),on='04-22',say=('It is Earth Day','One light off, one walk more.'))
T(17,'books','Books and Paper Planes','Paper planes glide past the windows.',('#110d08','#e9c48c','#5c4222'),['reading'],(['paper','pencil'],['#f0cf9c','#ffffff'],7),([],dict(colors=['#e9c48c','#ffffff'],size=[2,4],count=16)),dict(do='swarm',item='plane',way='across',colors=['#ffffff','#e9c48c'],count=10,size=.9),on='04-23')
T(18,'koinobori',"Children's Day",'Carp streamers swim by and can be ridden.',('#050d18','#7cc4ff','#1c4f8a'),['paperhat'],(['carp'],['#e5484d','#5b9dff'],10),(['petal'],dict(count=14)),dict(do='ride',item='carp',way='sky',colors=['#e5484d','#ffffff'],size=1.5),on='05-05',regions=['JP','KR'],gap=44)
T(19,'tulips','Tulip Festival','Windmills turn and petals fly.',('#0d0a12','#ffb02e','#8a2a30'),['cap'],(['tulip','mill','tulipy'],['#e5484d','#ffd35c'],8),(['petalr','petalm'],dict(count=24)),dict(do='swarm',item='petalr',**{'with':'petalm'},spin=True,colors=['#f0616d','#ffab2e'],count=16,size=1.2),regions=['NL'])
T(20,'vesak','Lotus Lanterns','Warm lights rise from the water.',('#0c0812','#ffb7a0','#7a3a5a'),['lotuscap'],(['lotus'],['#ff9dbd','#ffd35c'],9),([],dict(colors=['#ffd35c','#ff9dbd'],size=[2,5],count=16)),dict(do='rise',item='lotus',colors=['#ffd35c','#ff9dbd'],count=7,size=.9),moves='vesak',regions=['LK','TH','MM','SG','MY','VN','KR','ID'],gap=40,stars=8)
T(21,'arcade','Retro Arcade','Neon steps across the window tops.',('#07060f','#ff5fd0','#2a1a80'),['visor'],(['gem','pixel'],['#39f3ff','#ff4fd8','#ffe14d'],6),([],dict(colors=['#39f3ff','#ff4fd8','#ffe14d'],size=[2,4],sway=0,speed=[40,90])),dict(do='steps',item='gem',colors=['#39f3ff','#ff4fd8','#ffe14d']),gap=26)
T(22,'dragon-boat','Dragon Boat Festival','Rice dumplings tumble down to be stacked.',('#041110','#6fd9a8','#17604e'),['straw'],(['bamboo','dumpling'],['#5fbf5a','#f0cf9c'],8),(['leafg'],dict(count=14)),dict(do='stack',item='dumpling',colors=['#5fbf5a'],count=4,size=1.1),moves='dragon',regions=CN)
T(23,'pride','Pride','A rainbow to slide down.',('#0a0810','#ff9ad1','#5a2a8a'),['rainbow'],('flag',['#e5484d','#ff9340','#ffd35c','#5fbf5a','#5b9dff','#a78bfa'],9),(['heart'],dict(count=12)),dict(do='ribbon',item='heart',colors=['#e5484d','#ff9340','#ffd35c','#5fbf5a','#5b9dff','#a78bfa']),gap=22,length=0)
T(24,'desert-starlight','Eid al-Adha and Desert Starlight','Starlight falls softly, ready to be caught.',('#070a1c','#f2cf78','#2b3a8a'),['starscarf'],(['fanous','moonlamp'],['#ffd35c','#63e0e8'],9),(['star3'],dict(size=[4,8],spin=20)),dict(do='catch',item='star3',colors=['#ffd35c','#ffffff'],count=5,size=1.2),moves='adha',regions=['SA','AE','EG','TR','PK','BD','ID','MY','MA','DZ','JO','QA','KW','OM'],stars=26,gap=40,say=('Eid Mubarak','Peace and good company.'))
T(25,'midsummer','Midsummer','Dandelion seeds and flower crowns.',('#0d0d05','#ffe066','#7a6a14'),['crownfl'],(['daisy'],['#ffffff','#ffd35c'],8),(['seed'],dict(count=18,speed=[8,18],sway=20,spin=20)),dict(do='swarm',item='seed',colors=['#ffffff','#ffe066'],count=16,size=1.),on='06-21',regions=['SE','FI','NO','DK','EE','LV'])
T(26,'island','Tropical Island','Surf along the dock, the crab has the ball.',('#03121a','#5fe0dc','#0c6a80'),['shades','lei'],(['palm','shell'],['#5fbf5a','#ff9dbd'],9),([],dict(colors=['#8fe3f2','#ffffff'],size=[2,5],count=14)),dict(do='ride',item='board',way='wave',colors=['#1f9fc8','#7fdcf0'],size=1.6),guest='pinch',gap=40)
T(27,'tanabata','Tanabata','Wishes on paper, swaying under the notch.',('#060a1a','#a9b8ff','#3a3a9a'),['antenna'],(['tag','tagy','tagb'],['#ee4fa5','#ffd35c','#63e0e8'],9),(['star3'],dict(size=[3,7],count=16)),dict(do='swarm',item='tag',**{'with':'tagb'},colors=['#ffd35c','#ffffff'],count=14,size=.9),on='07-07',regions=['JP'],gap=24,length=8,stars=22)
T(28,'balloons','Hot Air Balloons','Small balloons drift up past your work.',('#0a1120','#9cc8ff','#3a5f9a'),['beret'],(['flagb','flagw','flagr'],['#5b9dff','#ffffff','#e5484d'],7),([],dict(colors=['#ffffff'],size=[3,7],alpha=.25,count=10)),dict(do='rise',item='airship',colors=['#ff9340','#ffffff','#5b9dff'],count=6,size=1.),on='07-14',regions=['FR'],gap=22,length=0)
T(29,'deep-sea','Glowing Deep Sea','Jellyfish pulse in the dark.',('#020811','#5fd8ff','#0d3a7a'),['snorkel'],(['jelly','bubble'],['#a78bfa','#63e0e8'],8),(['bubble'],dict(count=18,size=[4,9],spin=0)),dict(do='swarm',item='jelly',**{'with':'bubble'},way='up',colors=['#a78bfa','#63e0e8','#ffffff'],count=14,size=1.),gap=36)
T(30,'matsuri','Summer Night Festival','Goldfish in a pond on the dock.',('#10060a','#ff9a5c','#8a2030'),['band'],(['lantern'],['#e5484d','#ffcb47'],9),([],dict(colors=['#ffd35c','#ff9340'],size=[2,4],count=14)),dict(do='fish',item='fish',colors=['#2a86c8','#7fd0f2']),regions=['JP'],gap=36)
T(31,'critters','Cat and Critter Week','A ball of yarn rolls away.',('#120a10','#ffa9c4','#7a3a5c'),['cathat'],(['yarn'],['#ff9dbd'],8),([],dict(colors=['#ff9dbd','#ffd35c'],size=[3,5],count=12)),dict(do='unroll',item='yarn',colors=['#ff8fb5']),on='08-08',gap=36)
T(32,'perseids','Perseid Meteor Shower','Shooting stars, close enough to ride.',('#03050f','#b7c8ff','#23307a'),['antenna'],(['star3'],['#ffd35c','#b7c8ff'],6),(['star3'],dict(size=[3,7],speed=[50,110],count=14)),dict(do='ride',item='comet',way='sky',colors=['#ffd35c','#ffffff'],trail=['#ffd35c','#ff9340','#ffffff'],size=1.4),on='08-12',stars=34,gap=36)
T(33,'friendship','Raksha Bandhan and Friendship','Threads that tie people together.',('#140806','#ffae5c','#8a2a50'),['bracelet'],(['bead'],['#ff9340','#ee4fa5'],8),(['petalm'],dict(count=14)),dict(do='lights',beads=True,item='bead',colors=['#ff9340','#ee4fa5','#ffd35c','#e5484d']),moves='rakhi',regions=IN,gap=36,say=('Happy Raksha Bandhan','Call your brother or sister.'))
T(34,'tomatina','Tomato Week','Splat. It washes off by itself.',('#140505','#ff7a66','#8a1c1c'),['swim'],(['tomato'],['#e5484d','#5fbf5a'],7),(['tomato'],dict(count=8,size=[6,10])),dict(do='toss',item='tomato',colors=['#e5484d','#ff6b5e','#c9303a'],count=8),regions=['ES'],gap=32)
T(35,'onam','Onam','A carpet of flowers grows on the dock.',('#081006','#ffd24a','#2f7a30'),['garland'],(['leafg','petalm'],['#5fbf5a','#ffab2e'],7),(['petalm','petal'],dict(count=24)),dict(do='build',item='rangoli',flat=True,colors=['#ff9340','#ffd35c','#ee4fa5','#ffffff'],size=1.9),moves='onam',regions=IN,say=('Happy Onam','May the table be full.'))
T(36,'ganesh-chaturthi','Ganesh Chaturthi','Sweet modaks, thrown and caught.',('#150803','#ffb03b','#9a3a10'),['pheta'],(['modak','petalm'],['#ff9340','#ffd35c'],7),(['petalr','petalm'],dict(count=22)),dict(do='juggle',item='modak',colors=['#f0cf9c','#ffd35c']),moves='ganesh',regions=IN,say=('Happy Ganesh Chaturthi','May every start go well.'))
T(37,'back-to-school','Back to School','Skating across the dock on an eraser.',('#0b0f1a','#ffd85c','#2c4a8a'),['grad'],(['pencil'],['#ffd35c','#ff9dbd'],8),(['paper'],dict(count=10)),dict(do='ride',item='eraser',way='dock',colors=['#5b9dff','#ffffff','#ff9dbd'],size=1.5),gap=28)
T(38,'mid-autumn','Mid-Autumn Festival','Echo visits under a full moon.',('#0a0a18','#ffdf8a','#5a4a1c'),['moonband'],(['fullmoon','lantern'],['#ffe9c4','#e5484d'],9),([],dict(colors=['#ffe9c4'],size=[2,5],count=14)),dict(do='catch',item='mooncake',colors=['#f0cf9c','#ffd35c'],count=4),moves='autumn',regions=CN,version=2,guest='echo',gap=42,stars=18,say=('Happy Mid-Autumn Festival','Look at the moon tonight.'))
T(39,'autumn','Autumn Leaves','A heap of leaves, and a dive into it.',('#120a05','#ff9d4d','#7a3512'),['leafscarf'],(['maple','mapler'],['#ff9340','#e5484d'],8),(['maple','mapler'],dict(count=24,size=[7,13],sway=18,spin=90)),dict(do='pile',item='maple',**{'with':'mapler'},colors=['#ff9340','#e5484d']),on='09-23')
T(40,'harvest-fair','Harvest Fair','Acorns bounce around like pinballs.',('#110b05','#f0b860','#6b4318'),['felt'],(['pretzel','flagb','flagw'],['#a8703f','#5b9dff','#ffffff'],8),(['acorn'],dict(count=10)),dict(do='bounce',item='acorn',colors=['#a8703f'],count=9),regions=['DE','AT','CH'])
T(41,'navratri','Navratri','Dandiya sticks spin all the way down.',('#10050f','#ff8ad0','#7a1a6a'),['dupatta'],(['mirrorw','petalm'],['#a78bfa','#ffd35c','#63e0e8'],8),([],dict(colors=['#ffd35c','#ee4fa5','#63e0e8'],size=[2,5],count=22)),dict(do='glide',item='stick2',spin=True,colors=['#ffd35c','#ee4fa5','#63e0e8'],size=1.),moves='navratri',regions=IN,say=('Happy Navratri','Nine nights, good shoes.'))
T(42,'dussehra','Dussehra','Flaming arrows at paper targets.',('#150604','#ffb845','#9a1c14'),['archer'],(['torch','petalm'],['#ff9340','#ffd35c'],8),(['petalm'],dict(count=18)),dict(do='shoot',item='target',**{'with':'arrow'},low=True,trail=['#ff9340','#ffd35c'],colors=['#ff9340','#ffd35c','#ffffff'],count=5,size=1.3),moves='dussehra',regions=IN,say=('Happy Dussehra','Good wins in the end.'))
T(43,'pumpkin-patch','Pumpkin Patch','Small pumpkins to stack.',('#120904','#ff9c45','#7a3a0c'),['pumpcap'],(['pumpkin'],['#ff9340','#37803f'],8),(['maple'],dict(count=16)),dict(do='stack',item='pumpkin',colors=['#ff9340'],count=4,size=1.2),gap=36)
T(44,'halloween','Halloween','Wisp floats past the pumpkins and candy.',('#0a0612','#9dff6a','#4a1f80'),['witch'],(['ghosty','pumpkin','candy'],['#ffffff','#ff9340','#9dff6a'],8),([],dict(colors=['#9dff6a','#a78bfa'],size=[2,5],count=16)),dict(do='catch',item='candy',colors=['#ff9340','#9dff6a'],count=5,size=1.1),version=2,guest='wisp',on='10-31',gap=36,say=('Happy Halloween','Mind the notch.'))
T(44,'day-of-the-dead','Day of the Dead','Paper banners, marigolds, a sugar skull.',('#12060e','#ffab2e','#8a1c5a'),['marigold'],(['banner','bannert','bannero'],['#ee4fa5','#2cc4c0','#ff9340'],11),(['petalm'],dict(count=30,sway=16)),dict(do='swarm',item='petalm',**{'with':'skull'},spin=True,colors=['#ffab2e','#ee4fa5','#2cc4c0'],count=16,size=1.1),guest='lupe',gap=24,length=0,twinkle=False,**{'from':'11-01','to':'11-04'},regions=['MX'])
T(45,'diwali','Diwali','Oil lamps glow, sparklers rain gold.',('#0d0614','#ffc04a','#7a3a10'),['festive','garland'],(['diya'],['#ffc04a','#ff9340'],9),(['petalm'],dict(count=20)),dict(do='sparkler',item='sparkler',colors=['#ffe08a','#ffb13d','#fff8df']),moves='diwali',regions=IN,gap=38,length=3,say=('Happy Diwali','Light in every corner.'))
T(46,'sky-lanterns','Loy Krathong and Yi Peng','Lanterns rise past the open windows.',('#060b18','#ffc27a','#1f4a7a'),['whitefl'],(['sky','lotus'],['#ff9340','#ffd35c'],8),([],dict(colors=['#ffd35c','#ff9340'],size=[2,5],count=14)),dict(do='rise',item='sky',colors=['#ffd35c','#ffffff'],count=9,size=1.1),moves='krathong',regions=['TH','LA'],gap=38,stars=20)
T(47,'thanksgiving','Cozy Harvest','Pie on the dock, and somebody sneaks a slice.',('#130806','#f0a060','#7a2a20'),['cosy'],(['corn','maple','pie'],['#ffd35c','#ff9340'],8),(['mapler'],dict(count=14)),dict(do='feast',item='pie',colors=['#a8703f','#ffe9c4','#e5484d'],size=1.5),moves='thanks',regions=['US'],gap=36)
T(48,'first-snow','First Snow','Icicles grow under the notch and ring.',('#070b12','#bfe3ff','#34567a'),['muffs','scarf'],(['icicle'],['#cfeaff','#ffffff'],8),(['flake'],dict(count=32,size=[4,10])),dict(do='icicles',item='icicle',colors=['#e4f5ff','#bfe3ff','#ffffff']),gap=20,length=0,twinkle=False)
T(49,'gingerbread','Gingerbread Week','Gumdrops bounce like rubber balls.',('#120a06','#ffb38a','#6b3a1c'),['candyhat'],(['cookie','gumdrop','gumb'],['#a8703f','#ee4fa5'],8),([],dict(colors=['#ffffff','#ffc9d8'],size=[3,6],count=20)),dict(do='bounce',item='gumdrop',**{'with':'gumb'},colors=['#ee4fa5','#63c7ff'],count=9,size=1.1),on='12-06',gap=32)
T(50,'winter-market','Winter Market','Marshmallows hop into the cocoa.',('#100a07','#f5b98a','#5c3420'),['pompom','cosy'],(['mug','star3'],['#e5484d','#ffd35c'],8),(['flake'],dict(count=24)),dict(do='mug',item='mallow',**{'with':'mug'},colors=['#ffffff','#b9825a'],count=5),gap=36)
T(51,'christmas','Christmas','Help untangle the fairy lights.',('#050807','#ff8076','#1f8a5b'),['santa'],('bulb',['#ff5d5d','#ffc94d','#4fd69c','#6fb6ff'],6),(['flake'],dict(count=26)),dict(do='lights',item='star3',colors=['#ff5d5d','#ffc94d','#4fd69c','#6fb6ff']),gap=28,length=4,cable='#2f5443',**{'from':'12-17','to':'12-26'},moments=[dict(on='12-24',at='18:00',title='It is Christmas Eve',body='Close the laptop a little earlier tonight.'),dict(on='12-25',at='08:00',title='Merry Christmas',body='Have a warm and happy day.',burst=True)])
T(52,'countdown','Year-End Countdown','A mirror ball drops at the top of every hour.',('#080709','#ffe0a0','#6b5420'),['party','glam'],(['disco','flute'],['#ffd35c','#ffffff'],8),([],dict(colors=['#ffd35c','#ffffff','#f0b94a'],size=[3,6],count=24,spin=200)),dict(do='mirror',item='disco',colors=['#ffd35c','#ff7d8e','#6fb6ff','#ffffff']),hourly=True,gap=36,**{'from':'12-27','to':'12-31'},moments=[dict(on='12-31',at='18:00',title='Last evening of the year',body='Thank you for a good one.')])
T(8,'ramadan','Ramadan and Eid al-Fitr','Lanterns sway while stars fall.',('#060a1e','#ffd98a','#2a3f9a'),['starscarf'],(['fanous','moonlamp','star3'],['#ffd35c','#63e0e8'],9),(['star3'],dict(size=[3,8],count=18,spin=20)),dict(do='catch',item='star3',colors=['#ffd35c','#ffffff'],count=5,size=1.2),moves='fitr',regions=['SA','AE','EG','TR','PK','BD','ID','MY','MA','DZ','JO','QA','KW','OM'],stars=30,gap=38,say=('Eid Mubarak','A joyful day to you and yours.'))
T(0,'rain','Rainy Day','It is raining outside, so it rains in here.',('#070b12','#7cc4ff','#234a70'),['souwester'],None,([],dict(colors=['#8fd0ff','#6fb4ea'],size=[5,10],speed=[150,230],sway=0,spin=0,count=34,alpha=.55,streak=True)),None,when='rain')
T(0,'starlight','Starlight','Small stars come out after sunset.',('#06070f','#a9b8ff','#2a2f6a'),None,None,None,None,when='night',stars=30)
for d in themes:
    if d['id'] in ('rain','starlight'):del d['colors']
EVERYDAY=[('knit-scarf','Knitwear',['knit','scarf']),('detective','Detective',['detective']),('chef','Chef',['chef']),('crown','Crown',['crown']),('explorer','Explorer',['explorer','bowtie']),('sport','Sporty',['sport']),('wizard','Wizard',['wizard']),('gentle','Bow tie',['bowtie']),('summer','Holiday',['shades','lei']),('graduate','Graduate',['grad','reading'])]
def main():
    root=Path('themes')
    for d in themes:
        f=root/d['id']/'theme.json';f.parent.mkdir(parents=True,exist_ok=True)
        if f.exists():
            old=json.loads(f.read_text('utf8'));d['version']=old['version']
            if {**old,'version':0}!={**json.loads(json.dumps(d)),'version':0}:d['version']=old['version']+('--fresh' not in sys.argv)
        text=json.dumps(d,ensure_ascii=False,indent=1);import re
        f.write_text(re.sub(r'\[\s+([^\[\]{}]*?)\s+\]',lambda m:'['+re.sub(r',\s+',', ',m[1])+']',text)+'\n','utf8',newline='\n')
    Path('app/wardrobe.json').write_text(json.dumps([dict(id=a,name=b,outfit=wear(*c)) for a,b,c in EVERYDAY],indent=1)+'\n','utf8',newline='\n');print(len(themes),'themes')
if __name__=='__main__':main()
