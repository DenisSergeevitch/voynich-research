"""Self-contained local reader. Native Yale JPEG streams remain byte-identical."""
from pathlib import Path
from html import escape
import argparse,json,re,base64,hashlib,csv
from labels import HERE,ROOT,parse,split

MS=ROOT/"voynich_resources/yale/image_index.json"
YALE="https://collections.library.yale.edu"
KNOWN={"68r":"1006196","73v":"1006207","75v":"1006209","77r":"1006212","82v":"1006223","84r":"1006226",
       "88r":"1037112","88v and 89r":"1006233","99r":"1006246","99v":"1006247"}
REGIONS={
"f99r.1":("99r",221,247,425,593),
"f99r.19":("99r",219,965,420,694),
"f99r.32":("99r",202,1580,430,667),
"f99r.45":("99r",182,2288,417,699),
"f99v.14":("99v",332,880,376,614),
"f99v.25":("99v",350,1505,374,737),
"f99v.2":("99v",515,116,494,614),
"f99v.3":("99v",592,116,995,402),
"f99r.14":("99r",1500,290,1160,600),
"f89r1.4":("88v and 89r",3630,110,700,846),
"f89r1.3":("88v and 89r",3282,137,582,773),
"f89r1.25":("88v and 89r",3150,2532,648,1111),
"f99v.31":("99v",2223,1535,462,767),
"f99v.29":("99v",1362,1647,550,537),
"f68r1.26":("68r",266,1773,279,210),
"f68r1.1":("68r",1430,376,515,190),
"f89r2.5":("88v and 89r",7700,205,1170,875),
"f89r2.22":("88v and 89r",6545,2278,754,300),
"f75v.37":("75v",1715,1250,691,802),
"f84r.11":("84r",1550,190,900,700),
"f84r.12":("84r",2077,204,573,559),
"f73v.23":("73v",1018,1280,605,500),
"f77r.3":("77r",430,175,715,350),
"f82v.44":("82v",1590,2240,870,860),
"f88r.15":("88r",1080,1010,650,600),
"f73v.1":("73v",830,405,700,630),
}
MARK={
"f68r1.26":(414,1840,511,1930),"f68r1.1":(1632,388,1756,450),
"f89r2.5":(8163,566,8383,678),"f89r2.22":(6767,2380,6982,2477),
"f99r.14":(1928,551,2143,672),"f99v.2":(585,183,760,294),
"f84r.12":(2292,395,2425,468),"f82v.44":(1926,2700,2027,2781),
"f75v.37":(2159,1592,2280,1673),"f84r.11":(1905,414,2025,484),
"f73v.1":(1202,588,1280,642),"f88r.15":(1343,1240,1462,1326),
"f73v.23":(1342,1394,1448,1481),"f77r.3":(838,364,952,445),
"f89r1.4":(4078,328,4254,455),"f99v.3":(840,202,967,277)
}
SPECIAL={"f68r1.1":6,"f89r2.22":4,"f99v.3":0}
def scans(folders):
    assert hashlib.sha256(MS.read_bytes()).hexdigest()=="3c59a5759c384faab8d5cd073a07b1c6f3278c6da8a1cc8ddbba109c60351e19"
    index={r["label"]:r for r in json.loads(MS.read_text())}
    defs=[];meta={}
    for p,oid in KNOWN.items():
        m=index[p]
        assert m["url"]==f"{YALE}/iiif/2/{oid}/full/full/0/default.jpg"
        path=next((q/(oid+".jpg") for q in folders if (q/(oid+".jpg")).is_file()),None)
        if path is None:raise ValueError(f"Need {m['url']} as {oid}.jpg")
        data=path.read_bytes()
        if hashlib.sha256(data).hexdigest()!=m["sha256"]:raise ValueError(f"Changed scan {path}")
        meta[oid]={k:m[k] for k in ("label","url","sha256","width","height")}
        defs.append(f'<image id="n{oid}" width="{m["width"]}" height="{m["height"]}" href="data:image/jpeg;base64,{base64.b64encode(data).decode()}"/>')
    return "".join(defs),meta

def locref(loc):
    p,x,y,w,h=REGIONS[loc]
    return f"{YALE}/iiif/2/{KNOWN[p]}/{x},{y},{w},{h}/full/0/default.jpg"

def build(folders,out,include=None):
    defs,meta=scans(folders)
    used={};z,_=parse("ZL");i,_=parse("IT")
    def fig(loc,title,desc,extra=""):
        p,x,y,w,h=REGIONS[loc];oid=KNOWN[p];m=meta[oid]
        assert 0<=x<=x+w<=m["width"] and 0<=y<=y+h<=m["height"]
        vals=[split(a[loc]["raw"])[SPECIAL.get(loc,0)] for a in (z,i)]
        assert vals[0]==title and (vals[1]==title or loc=="f99r.1"),(loc,vals,title)
        assert loc not in used
        used[loc]=dict(oid=oid,xywh=(x,y,w,h),link=locref(loc),raw_zl=z[loc],raw_it=i[loc],focus=MARK.get(loc))
        mark=""
        if loc in MARK:
            a,b,c,d=MARK[loc];assert x<=a<c<=x+w and y<=b<d<=y+h
            mark=f'<path class="mark" d="M{a} {d+9}H{c}" stroke-width="{max(2.5,0.006*w):.2f}" fill="none"/>'
        return (f'<figure><button class="photo" type="button" aria-label="Agrandir {loc}, {title}">'
            f'<svg viewBox="{x} {y} {w} {h}" role="img" aria-label="{escape(desc)}"><use href="#n{oid}"/>{mark}</svg></button>'
            f'<figcaption><a href="{locref(loc)}">{loc}</a> <code>{title}</code>{extra}<span>{desc}</span></figcaption></figure>')
    def grid(*cards,size="192",cols=None):
        return f'<div class="grid" style="--n:{cols or len(cards)};--h:{size}px">'+"".join(cards)+"</div>"
    def note(title,body):return f'<aside><b>{title}</b> {body}</aside>'
    def block(title,body):return f'<h2>{title}</h2><p>{body}</p>'
    def link(url,title):return f'<a href="{escape(url)}">{title}</a>'
    def wiki(key,title):return link(f"https://github.com/alxbouchard/voynich-research/blob/{BASE}/research/2026-11-18-{key}",title)
    def page(topic,heading,body,sources):
        j=len(pages)+1
        pages.append(f'<article id="p{j}"><header><b>MS 408</b> / {topic}<span>Voynich &nbsp; · &nbsp; 13 décembre 2026</span></header>'
                     f'<h1>{heading}</h1>{body}<footer><span>Yale · Beinecke, MS 408 &nbsp; / &nbsp; {sources}</span><strong>{j:02}</strong></footer></article>')
    BASE="de4f5e72ddb645c4b6a31a8dc12ba9d9d33261af"
    pages=[]
    page("L’inscription dans le dessin","Un mot sur un objet",
        '<p class="lead">Sur le feuillet 99, l’encre des inscriptions se trouve dans le contour même des récipients. Trois mots différents sont lisibles sur trois pots rouges du recto.</p>'+
        grid(fig("f99r.19","oparal","Sur le corps du deuxième pot."),
             fig("f99r.32","tsholdy","Dans la bande claire du troisième."),
             fig("f99r.45","yteoldy","Sur le quatrième, près du bord gauche."),size=250)+
        block("Le même genre de récipient, plusieurs inscriptions","Les deux transcriptions principales s’accordent aux trois endroits ci-dessus. Une étiquette pourrait désigner le contenu, la préparation, une quantité ou une catégorie de pot. Aucun de ces sens ne découle de sa seule position.")+
        grid(fig("f99r.1","okaradag","Lecture ZL. Takahashi donne okoramog.",""),
             fig("f99v.14","okoldody","Deuxième récipient du verso."),
             fig("f99v.25","darolaly","Troisième récipient du verso."),size=150)+
        note("Mode de lecture.","Les lettres en vert sont des transcriptions EVA des signes. Elles décrivent les formes sans indiquer les sons ou le sens. Dans la version interactive, cliquer sur un dessin pour l’agrandir ou sur sa référence pour consulter Yale."),
        link(YALE+"/catalog/2002046?child_oid=1006246","f99r")+' · '+link(YALE+"/catalog/2002046?child_oid=1006247","f99v"))
    page("Racine","Les trois emplois de <em>otoldy</em>",
        '<p class="lead">Cette suite est commune à trois légendes végétales. Les dessins diffèrent par leur orientation, leur couleur et leur ramification.</p>'+
        grid(fig("f99v.2","otoldy","Axe rouge à nombreuses ramifications. L’inscription se trouve en haut à gauche."),
             fig("f89r1.4","otoldy","Masse brune striée sous des feuilles découpées. L’inscription est à sa droite."),size=237)+
        grid(fig("f99r.14","otoldy","Le mot se trouve entre une pointe rouge et un fragment clair à longues divisions. L’ordre des étiquettes favorise ce dernier, avec une incertitude."),size=172)+
        block("Un autre feuillet a bien fourni un troisième exemple","En partant de f99r et f99v, l’étude du dépôt a retrouvé le mot à f89r1.4 parmi 113 autres lignes de fragments dans ZL, après retrait des feuillets 99 et 102. Le rapprochement avait déjà été signalé en 2017. Le recto et le verso de f99 comptent pour une seule feuille.")+
        note("Ce qui limite la piste « racine ».","Sur cinq grandes pages de plantes contenant le mot dans la prose et sur cinq autres sans lui, deux lecteurs IA voient une racine dans les dix dessins. Avec ce critère, le mot ne distingue aucune paire. Le dessin tronqué de f99r reste indéterminé."),
        wiki("mots-des-images/RAPPORT.md","Inventaire et réserves")+' · '+link("https://www.voynich.ninja/showthread.php?mode=linear&pid=15592&tid=2013","MarcoP, 2017"))
    page("Racine","Peut-on prévoir une fourche ?",
        '<p class="lead">À f89r1, deux mots qui finissent en <em>dam</em> accompagnent deux bases divisées. Une prédiction a été consignée avant la recherche sur trois autres panneaux.</p>'+
        grid(fig("f89r1.3","oldam","Premier rang. Le dessin central a deux bras minces."),
             fig("f89r1.25","saldam","Dernier rang. Deux branches dominent selon les lecteurs."),size=203)+
        block("Une seule autre étiquette correspondait sur 69","Sur le rang de f99v, les deux lecteurs IA ont classé le dessin visé parmi ceux à deux bras, sans voir les mots. Ils en ont classé un deuxième dans la même catégorie, sur cinq dessins au total.")+
        grid(fig("f99v.31","doldam","Prédiction réussie. Les deux bras se croisent."),
             fig("f99v.29","okeodor","Autre dessin du même rang classé à deux bras."),size=200)+
        note("Une piste fragile.","La finale a été retenue après avoir vu les deux premiers cas. Un seul exemple a ensuite été prédit. En prose, <i>oldam</i> revient sur le feuillet 34, où les bases végétales ont plus de deux bras. Aucune traduction de <i>dam</i> n’est acquise."),
        link("https://github.com/alxbouchard/voynich-research/blob/3d926b0/research/2026-11-18-racines-fourchues/finale-dam/PREDICTION.md","Prédiction antérieure")+' · '+wiki("racines-fourchues/finale-dam/RAPPORT.md","Votes et témoins"))
    page("Étoile","Une étoile et le texte du haut",
        '<p class="lead">À f68r1, le groupe lu <em>otor</em> à côté d’une étoile est aussi le septième groupe de la première ligne. Le premier petit rond de l’étiquette et le second dans le texte sont pâles.</p>'+
        grid(fig("f68r1.26","otor","À droite de l’étoile isolée du bord gauche. Le dernier trait remonte."),
             fig("f68r1.1","otor","Entre opcheeol et choctheeey. Une ancienne lecture donne otar."),size=177)+
        '<div class="excerpt">shokchy · chteey · choteey · cphol · cheor · opcheeol · <strong>otor</strong> · choctheeey · okchoal</div>'+
        block("Un nom commun écrit partout laisserait une autre trace","Sur les deux premiers panneaux de f68r, on compte 53 légendes. Takahashi en lit 52 d’un seul mot, toutes différentes. Zandbergen et Landini en lisent 51, toutes différentes aussi. Sur les 299 lignes d’étiquettes zodiacales, aucune ne contient le mot entier <i>otor</i> dans ces deux éditions.")+
        grid(fig("f99v.3","otor","Entre les racines rouges, le groupe précède chy, séparé par le dessin. Le dernier signe touche la tige. Une autre transcription donne otos."),size=164)+
        note("Un nom particulier reste possible.","Au sein du dépliant, des associations avec un panneau voisin produisent aussi des correspondances. La reprise d’un mot ne suffit pas à identifier l’astre ou à relier une phrase à cette étoile."),
        wiki("mots-des-images/etoiles/texte-voisin/RESULTAT.md","Neuf comparaisons")+' · '+wiki("mots-des-images/etoiles/texte-voisin/otor-note.md","Douze panneaux zodiacaux"))
    page("Personnages","Deux baigneuses et le même mot",
        '<p class="lead">Une inscription se répète près de deux figures, dans des scènes où des traits descendent d’une structure suspendue au-dessus d’un bassin vert.</p>'+
        grid(fig("f75v.37","otoly","À droite de la rangée, c’est le mot inférieur d’une paire. Au-dessus, on lit olkchy."),
             fig("f84r.11","otoly","Au-dessus du front de l’avant-dernière figure. Le mot est seul."),size=249)+
        block("Une seule feuille matérielle","Les feuillets 75 et 84 forment le même bifeuillet. À f84r, les deux inscriptions voisines sont <i>okolshy</i> et <i>dshedy</i>. Le dessin commun pourrait être la figure, sa place dans le bassin ou le dispositif suspendu. Le classement utilisé ici ne renseigne ni sur le sexe ni sur une éventuelle grossesse.")+
        grid(fig("f73v.23","otedy","Entre une étoile et une tête, vers 9 h 30 sur l’anneau intérieur."),
             fig("f77r.3","otedy","Sous la bande verte, entre deux ouvertures bleues."),size=151)+
        note("Une différence qui compte.","Sur 47 lignes d’un seul mot en accord près de figures des bains, <i>otoly</i> et <i>otedy</i> reviennent deux fois chacun. En réunissant les paires de f75v, <i>otoly</i> ne reste seul qu’une fois sur 29. <i>otedy</i> apparaît aussi sur deux des 31 lignes d’équipement comparables."),
        wiki("finale-au-dessin/objets/photos/NOTE.md","Localisation")+' · '+wiki("etoile-ou-figure/RAPPORT.md","Figures et équipements"))
    page("Plante","De la légende à la phrase",
        '<p class="lead">La légende <em>opcheor</em> et le cinquième mot de la ligne 22 ont les mêmes signes dans les deux transcriptions principales. Le texte sous la troisième rangée est éloigné du dessin de la première.</p>'+
        grid(fig("f89r2.5","opcheor","Dans le coude du fragment végétal 36, près d’une feuille verte."),
             fig("f89r2.22","opcheor","Au centre, juste avant opcheol. Une autre transcription propose opchear."),size=204)+
        '<div class="excerpt">kolches · sheol · qokeoefy · sheey · <strong>opcheor</strong> · opcheol · shody · sholdy …</div>'+
        block("Un second rapprochement dépend d’un espace","Le deuxième mot de la même ligne, <i>sheol</i>, est aussi le dernier mot de la légende voisine f89r2.4 chez Takahashi. Mais l’autre édition lit un seul groupe, <i>saloiinsheol</i>. S’appuyer sur les deux noms dans cet ordre exige de résoudre ce désaccord.")+
        block("Comment éprouver un candidat","Un nom de plante supposé donnerait des valeurs aux signes de la légende. On conserve ces valeurs et on en déduit à l’avance une lecture du mot suivant ou d’un mot d’une autre notice. Les signes déjà attribués doivent garder la valeur promise. Une lecture avancée à partir de l’aristoloche a déjà échoué au premier mot réservé.")+
        note("Une différence finale à expliquer.","Dans la phrase, <i>opcheor</i> et <i>opcheol</i> ne diffèrent que par leur dernier signe. Une flexion, deux noms proches ou une répétition modifiée sont possibles. L’image ne permet pas de choisir."),
        wiki("formes-souterraines/nom/photo/REPRISE.md","Cadres et variantes")+' · '+wiki("legendes-et-paragraphes/RAPPORT.md","Lecture éprouvée"))
    page("Rapprochements concurrents","Même graphie, autres scènes",
        '<p class="lead">Le groupe <em>okol</em> figure dans trois décors différents. Les deux éditions le donnent aux trois emplacements. Aucun trait de renvoi ne désigne sûrement l’objet.</p>'+
        grid(fig("f82v.44","okol","Entre la figure et le bord du bassin."),
             fig("f88r.15","okol","Entre une feuille verte et une tige courbée."),
             fig("f73v.1","okol","Entre les figures du zodiaque. Lecture visuelle incertaine."),size=194)+
        block("Ce que l’emplacement peut réellement prédire","L’inscription suivante de f84r montre un autre type de lien. Le mot <i>dshedy</i> se rencontre près d’une figure et d’un écoulement. Dans la prose des bains, 14 de ses 15 occurrences viennent au début d’une ligne.")+
        '<div class="pair">'+grid(fig("f84r.12","dshedy","Au-dessus de la figure à droite de la scène."),size=172)+
        '<div><h3>Cinq débuts de ligne prévus</h3><p>À f43r.9, f43v.13, f105v.3, f106r.44 et f115r.16, <i>dshedy</i> est bien en tête. Les deux premiers cas appartiennent au même feuillet.</p><p>Un effet de position est donc une autre explication possible de certaines régularités du texte.</p></div></div>'+
        note("La limite.","Le résultat porte sur la place du mot dans l’écriture. On ignore toujours ce que <i>dshedy</i> signifie."),
        link(f"https://github.com/alxbouchard/voynich-research/blob/{BASE}/voynich_phase14/results/image_audit.json","Phase 14")+' · '+wiki("etoile-ou-figure/DEBUTS.md","Prédictions"))
    strict=list(csv.DictReader((HERE/"inventaire/maxima.csv").open()))
    main={(r["kind"],r["length"]):r for r in strict if r["view"]=="joined" and r["units"]=="group"}
    def row(k,caption):
        a,b,c=[main[k,v] for v in ("full","2","3")]
        best=a["examples"] if int(a["max"])>1 and int(a["n_tied"])<=2 else ("Tous différents" if a["max"]=="1" else f'{a["n_tied"]} ex æquo')
        def cell(r):return f'{r["examples"].replace(".","").replace(" "," ou ")} ({r["max"]})'
        return f'<tr><th>{caption}</th><td>{a["n"]}</td><td>{best}'+(f' ({a["max"]})' if a["max"]!="1" else "")+f'</td><td>{cell(b)}</td><td>{cell(c)}</td></tr>'
    page("Mesure sur les transcriptions","Un élément commun caché ?",
        '<p class="lead">Nous avons cherché les suites identiques au début, au milieu et à la fin des mots, en comptant chaque suite une fois au plus par inscription. Le tableau donne les maxima, avec les effectifs entre parenthèses.</p>'+
        '<div class="scroll"><table><thead><tr><th>Classe</th><th>Cas</th><th>Mot entier</th><th>Deux signes</th><th>Trois signes</th></tr></thead><tbody>'+
        "".join(row(k,t) for k,t in [("Lf","Fragments"),("Lc","Récipients"),("Ls","Étoiles"),("Ln","Figures des bains"),("Lt","Conduits et bassins"),("Lz","Zodiaque")])+
        '</tbody></table></div>'+
        block("Les étoiles partagent-elles un signe ?","Sur les quatre panneaux portant des étiquettes d’étoiles concordantes, la paire <i>ol</i> est présente dans 13 mots sur 48. Elle se retrouve dans 39 légendes de fragments sur 130 et 12 d’équipements sur 31. Même <i>o</i>, présent dans 45 des 48 légendes d’étoiles, manque à trois d’entre elles. Les quatre panneaux sont sur le même bifeuillet.")+
        block("Comment les dénominateurs sont établis","Sur 719 lignes des six classes, 449 sont des mots simples identiques dans les deux transcriptions. Les dix paires documentées de f75v et les deux lignes du fragment 72 de f99r ont été réunies. Il reste 430 lignes admissibles d’un seul mot. Plusieurs lignes restantes peuvent encore dépendre du même objet. Les 53 positions de la planche 4 couvrent seulement les deux premiers panneaux de f68r, sans exiger l’accord entre éditions.")+
        note("Portée du calcul.","Les suites ch, sh, ckh, cth, cph et cfh comptent ici pour un signe. Les chiffres sont descriptifs. Une même suite de deux signes ne couvre même pas la moitié des légendes d’une classe du tableau. Une désignation exprimée autrement ou un nom propre reste possible.")+
        '<p class="meta">Les repères rouges de certaines vues sont ajoutés pour la lecture. Les photographies originales restent intactes. Crédits · Beinecke Rare Book and Manuscript Library, Yale University, MS 408. Les numéros après le point sont des identifiants de transcription, pas des lignes de prose systématiques.</p>',
        link("https://www.voynich.nu/transcr.html","Transcriptions")+' · '+link("https://www.voynich.nu/data/ZL3b-n.txt","ZL")+' · '+link("https://www.voynich.nu/data/IT2a-n.txt","IT"))
    assert sum(int(main[k,"full"]["n"]) for k in ("Lc","Lf","Ls","Ln","Lt","Lz"))==430
    assert set(REGIONS)==set(used)
    html=(HERE/"layout.html").read_text().replace("{{DEFS}}",defs).replace("{{PAGES}}","".join(pages))
    manifest=dict(scans=meta,regions=used,raw="Pixel dimensions on native scans; red lines indicate approximate reading position.")
    if include:
        with include.open("x",encoding="utf8") as f:json.dump(manifest,f,indent=2,sort_keys=True,ensure_ascii=False);f.write("\n")
    with out.open("x",encoding="utf8") as f:f.write(html)
    print(len(used),"details",len(pages),"pages",out.stat().st_size)
if __name__=="__main__":
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument("--scans",type=Path,action="append",required=True)
    p.add_argument("--out",type=Path,required=True)
    p.add_argument("--manifest",type=Path)
    args=p.parse_args()
    build(args.scans,args.out,args.manifest)
