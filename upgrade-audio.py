"""Expand Parlem B3 to six mocks; retain existing neural audio. Outputs upgraded/parlem-b3.html."""
import asyncio, base64, json, subprocess, tempfile
from pathlib import Path
import edge_tts

SOURCE = Path('parlem-b3.html')
OUT = Path('upgraded/parlem-b3.html')
VOICES = ('ca-ES-JoanaNeural', 'ca-ES-EnricNeural')
OFFICIAL = 'https://www.cpnl.cat/media/upload/arxius/activitats/Ensenyament/Models%20proves/B3_modelweb_maig26_def.mp3'
MATERIALS = 'https://www.cpnl.cat/xarxa/cnlsabadell/cursos-de-catala/avaluacio-i-certificacio/'

async def speak(text, voice, path):
    for attempt in range(3):
        try:
            await asyncio.wait_for(edge_tts.Communicate(text, voice, rate='-5%').save(str(path)), 90)
            if path.stat().st_size < 1000:
                raise RuntimeError('Empty audio')
            subprocess.run(['ffprobe','-v','error','-select_streams','a:0','-show_entries','stream=codec_name',str(path)],check=True,stdout=subprocess.DEVNULL)
            return
        except Exception:
            if attempt == 2: raise
            await asyncio.sleep(3*(attempt+1))

async def clip(text, start_voice):
    with tempfile.TemporaryDirectory() as td:
        d = Path(td)
        parts = []
        for i, line in enumerate(s.strip() for s in text.split('|') if s.strip()):
            p = d / f'{i}.mp3'
            await speak(line, VOICES[(start_voice+i)%2], p)
            parts.append(p)
        if len(parts) == 1:
            audio = parts[0].read_bytes()
        else:
            # Decode each turn to the same PCM format and insert natural pauses.
            samples=[]
            for i, part in enumerate(parts):
                if i: samples.append(b'\x00' * (24000*2*350//1000))
                samples.append(subprocess.check_output(['ffmpeg','-v','error','-i',str(part),'-f','s16le','-ac','1','-ar','24000','pipe:1']))
            audio=subprocess.check_output(['ffmpeg','-v','error','-f','s16le','-ac','1','-ar','24000','-i','pipe:0','-codec:a','libmp3lame','-b:a','64k','-f','mp3','pipe:1'],input=b''.join(samples))
        return 'data:audio/mpeg;base64,'+base64.b64encode(audio).decode('ascii')

# Original upper-A2 mocks; all strings below are authored for this trainer.
def rows(s): return [line.split(' ~ ') for line in s.strip().splitlines()]
def qs(s, listening=False):
    out=[]
    for t,p,a,b,c,k,e in rows(s):
        out.append({('script' if listening else 'text'):t,'prompt':p,'options':[a,b,c],'answer':int(k),'explain':e})
    return out

def mock(name,reading,match,locations,details,dialogue,tf,writing,speaking):
    mr=rows(match); replies=[r[1] for r in mr]; order=[6,2,8,0,4,9,1,7,5,3]
    opts=[replies[i] for i in order]
    lr=rows(locations); places=[r[1] for r in lr]; order2=[4,1,6,0,5,3,7,2]
    po=[places[i] for i in order2]
    return dict(name=name,reading=qs(reading),matchOptions=opts,matching=[[r[0],order.index(i),r[2]] for i,r in enumerate(mr[:6])],places=po,locationAudio=[dict(script=r[0],prompt='On són?',options=po,answer=order2.index(i),explain=r[2]) for i,r in enumerate(lr[:4])],detailAudio=qs(details,True),dialogue=dialogue,tf=[[p,k=='V',e] for p,k,e in rows(tf)],writing=dict(zip(['notice','message','tasks','model'],[writing[0],writing[1],writing[2],writing[3]])),speaking=speaking)

C=mock('Mock C · Housing & neighbourhood · Challenge', '''
LLOGUER. Pis de dues habitacions a tocar de l'estació. El preu inclou l'aigua, però la llum va a part. Es pot visitar entre setmana a partir de les sis; els dissabtes, només amb cita prèvia. ~ Què ha de saber una persona interessada? ~ Totes les despeses estan incloses. ~ Pot visitar-lo dissabte si ho ha acordat abans. ~ Les visites entre setmana acaben a les sis. ~ 1 ~ Només amb cita prèvia means only by appointment; a partir de means starting at, not until.
Diumenge el temps serà força estable a la costa fins al vespre. A l'interior, en canvi, els núvols del matí donaran pas a ruixats a la tarda. Les temperatures baixaran sobretot dilluns. ~ Què passarà diumenge? ~ A l'interior pot ploure després de dinar. ~ A la costa plourà durant tot el matí. ~ La baixada principal de temperatura serà diumenge. ~ 0 ~ En canvi contrasts the two areas; the temperature drop is mainly on Monday.
Busquem algú per acompanyar una senyora gran a fer encàrrecs tres matins a la setmana. No és necessari que tingui cotxe, ja que viu a prop de les botigues. Es valorarà que sàpiga parlar català. ~ Quina característica és un avantatge però no una obligació explícita? ~ Treballar tres matins. ~ Acompanyar la senyora. ~ Saber parlar català. ~ 2 ~ Es valorarà means it is desirable, whereas the schedule and duties are part of the job.
AVÍS ALS VEÏNS. Dimarts es revisarà la instal·lació de gas. Si no podeu ser a casa al matí, deixeu un telèfon de contacte a la porteria abans de dilluns al vespre. No cal que hi deixeu les claus. ~ Els veïns que no hi siguin dimarts al matí... ~ han de deixar les claus dilluns. ~ han de facilitar un número de telèfon abans de dilluns al vespre. ~ han d'anar a la porteria dimarts. ~ 1 ~ The notice requests contact details in advance, not keys.
La biblioteca ofereix un taller de conversa per a persones que ja entenen una mica de català. Les places són limitades. Si hi heu participat el trimestre passat, us podeu inscriure a partir de divendres; la resta, des de dimecres. ~ Qui es pot inscriure primer? ~ Qui no hi va participar el trimestre passat. ~ Qui ja va fer el taller. ~ Qui no entén gens el català. ~ 0 ~ La resta can register Wednesday; previous attendees must wait until Friday.
La botiga de mobles recull gratuïtament el moble vell quan us porta el nou, sempre que ho hàgiu demanat en fer la compra. Si ho demaneu el dia del lliurament, el servei té un cost. ~ Quan és gratuïta la recollida? ~ Sempre que es compri un moble vell. ~ Quan es demana als repartidors el mateix dia. ~ Quan se sol·licita en el moment de comprar. ~ 2 ~ Sempre que introduces a condition. A request at delivery is not free.
Laia: Et vaig dir que passaria a veure el pis a les set, però m'han avançat una reunió. Si encara hi ets a les vuit, m'hi acosto. Si no, ho deixem per demà. ~ Què proposa la Laia? ~ Anar-hi una hora més tard si és possible. ~ Confirmar la visita a les set. ~ Anul·lar definitivament la visita. ~ 0 ~ Encara hi ets means you are still there; tomorrow is the alternative.
Marc: He comprat les bombetes que em vas demanar, però són massa grans. Demà les canviaré. No en compris més, que a la botiga me les canviaran sense problema. ~ Què demana en Marc? ~ Que l'altra persona compri bombetes petites. ~ Que no compri més bombetes. ~ Que porti les bombetes a la botiga avui. ~ 1 ~ No en compris més is a negative request; Marc will exchange them himself.
Nora: M'has enviat l'adreça del carrer Major, però hi ha dos números 18, un al carrer i l'altre a la plaça. Em pots dir quin és abans que surti? ~ Què necessita la Nora? ~ Una adreça nova perquè s'ha traslladat. ~ Que l'acompanyin fins a la plaça. ~ Confirmar a quin dels dos llocs ha d'anar. ~ 2 ~ She has the number but needs to resolve which location is correct.
''','''
Has pogut parlar amb l'administrador? ~ Encara no, demà al matí el trucaré. ~ Encara no answers whether the action has happened.
Et fa res si obro la finestra? ~ I tant que no, aquí fa molta calor. ~ I tant que no grants permission emphatically.
Quants rebuts de la llum ens falten? ~ Només en falta un, el del mes passat. ~ En refers to an indefinite quantity of bills.
On he de deixar la bicicleta? ~ Al pati de darrere, al costat de les escales. ~ The reply gives a precise place.
Per què t'has canviat de pis? ~ Perquè el lloguer de l'altre era massa car. ~ Perquè gives the reason for moving.
I si pintem el menjador aquest cap de setmana? ~ D'acord, però dissabte al matí no podré. ~ Accepts the suggestion but adds a constraint.
- ~ Sí, el rebut és de seixanta euros. ~ -
- ~ No, la finestra és nova. ~ -
- ~ A les escales hi ha molta llum. ~ -
- ~ En tinc dos de color blau. ~ -
''','''
Ja hem revisat la fitxa. Aquest mes no cal que pagui la quota, perquè va fer una transferència de més. Li podem imprimir un comprovant si el necessita. ~ 🏦 Oficina bancària ~ Quota, transferència and comprovant suggest a bank transaction.
La talla que s'ha emprovat li queda una mica ampla de cintura. Si vol, li podem escurçar els camals, però fins divendres no els tindrem a punt. ~ 👖 Botiga de roba ~ Talla, cintura and camals point to trousers and clothing alterations.
Si deixa la bicicleta avui, li podem canviar la cadena demà. La roda del darrere no està punxada; només li falta aire. ~ 🚲 Taller de bicicletes ~ Chain and rear tyre repair identify a bicycle workshop.
No cal que compri cap bitllet. Per renovar el carnet, porti una fotografia i el document d'identitat. Aquí podrà agafar llibres en préstec durant tres setmanes. ~ 📚 Biblioteca ~ The borrowing period and library card identify the place; bitllet is a distractor.
- ~ 🚉 Estació de tren ~ -
- ~ 🏠 Immobiliària ~ -
- ~ 💊 Farmàcia ~ -
- ~ 🛒 Supermercat ~ -
''','''
Has vist el lampista? | Sí, ha deixat la caixa d'eines sota l'aigüera. Abans era al passadís, però l'ha apartada perquè hi poguéssim passar. ~ On és ara la caixa? ~ 🚪 Al passadís ~ 🧰 Sota l'aigüera ~ 🪑 Damunt la taula ~ 1 ~ Ara asks for the current location; abans marks the old one.
Quedem a les sis davant del mercat? | Millor a tres quarts de sis, perquè a les sis tanquen la botiga on hem d'anar. ~ A quina hora quedaran? ~ 6.15 h ~ 6.00 h ~ 5.45 h ~ 2 ~ Tres quarts de sis is 5:45, not 6:45.
Tens el carnet de la piscina? | Me'l vaig deixar a la motxilla verda, però aquest matí l'he tret i l'he posat a la butxaca de la jaqueta. ~ On és el carnet? ~ 🧥 A la jaqueta ~ 🎒 A la motxilla ~ 🏊 A la piscina ~ 0 ~ The perfect l'he posat describes the latest action.
Com ha vingut la teva germana? | Volia venir en tren, però no hi havia servei. L'he anat a buscar amb cotxe i ara tornarà amb autobús. ~ Com ha arribat? ~ 🚆 En tren ~ 🚗 En cotxe ~ 🚌 En autobús ~ 1 ~ Distinguish the unrealised plan, completed arrival and future return.
Has fet els encàrrecs? | Ja he passat per la farmàcia i he comprat fruita. Ara he de tornar el llibre, i després aniré a buscar la nena. ~ Què farà immediatament? ~ 🏫 Recollir la nena ~ 🍎 Comprar fruita ~ 📚 Tornar el llibre ~ 2 ~ Ara he de introduces the immediate next task; després is later.
Quin dels dos pisos us ha agradat més? | El primer era més lluminós, però no tenia ascensor. Ens quedarem el segon, tot i que la cuina és més petita. ~ Quin pis han triat? ~ El segon, amb cuina més petita ~ El primer, sense ascensor ~ Encara no n'han triat cap ~ 0 ~ Tot i que means although; the decision is ens quedarem el segon.
''',"Ei, Mireia, has llegit l'avís de la comunitat? Han canviat el dia de la reunió. | Sí, havia de ser dimecres, però al final serà dijous a les set. Jo treballo fins a dos quarts de set. | Podem anar-hi junts. Vols que et passi a buscar a tres quarts de set? | Em va bé, però no em vinguis a buscar a casa. Seré a la parada del bus, davant del mercat. | D'acord. Jo volia proposar que posessin un llum a l'entrada, perquè al vespre no s'hi veu gaire. | Bona idea. Jo parlaré del soroll de la porta del garatge. Després podem fer un mos si no és massa tard. | Perfecte, fins dijous!", '''
La reunió es farà el dia que s'havia previst inicialment. ~ F ~ It was originally Wednesday and has moved to Thursday.
La Mireia acabarà de treballar mitja hora abans de la reunió. ~ V ~ Dos quarts de set is 6:30; the meeting is at 7.
Queden davant de casa de la Mireia. ~ F ~ She explicitly asks to meet at the bus stop by the market.
Volen parlar de dos problemes diferents. ~ V ~ One proposes lighting; the other wants to discuss garage-door noise.
''', ["AVÍS. Reunió de veïns el 14 de març a les 19 h al local de la planta baixa. Parlarem de millores a les zones comunes. Porteu propostes.","Hola! Hi aniràs? Jo plego a les sis. Podem quedar abans i després fer alguna cosa? — Èric",["Proposa una millora per a l'edifici i explica per què.","Digues quan i on quedareu.","Proposa una activitat després de la reunió."],"Hola, Èric! Sí, hi aniré. Voldria proposar que canviéssim el llum de l'entrada perquè al vespre no s'hi veu prou bé. Et va bé quedar a tres quarts de set davant del portal? Després de la reunió podem anar al bar de la cantonada i sopar-hi. Fins divendres!"], [
["Descriu una veïna que ha d'obrir la porta al tècnic i explica com la pot reconèixer.",['👩‍🦳','👓','🧣','👜'],"És una dona d'uns seixanta anys, de mitjana alçada. Té els cabells curts i blancs i porta ulleres. Normalment porta un mocador al coll i una bossa marró. Si la veus al portal, digues-li que vens a revisar el gas.","Combine appearance, typical clothes and a practical instruction. Avoid inventing too many details."],
["Explica què va fer la Sílvia dissabte passat per preparar el pis nou.",['🔑🏠','📦','🧹','🛒','🔨','🍽️'],"Dissabte la Sílvia va recollir les claus del pis nou. Després va portar-hi unes caixes i va netejar el menjador. Al migdia va anar a comprar material i, a la tarda, va muntar un moble amb un amic. Finalment van sopar al pis.","Use past actions, hi for the flat, and time connectors; describe all six scenes in order."],
["Abans comparties pis i ara vius sol/a. Explica com era abans, quan i per què vas canviar, compara les dues situacions i digues què prefereixes.",['🏠👥','🏠👤'],"Abans compartia pis amb dos amics. Ens ho passàvem bé, però hi havia poc espai i de vegades fèiem horaris diferents. Fa un any em vaig traslladar perquè volia estar més tranquil. Ara visc sol en un pis petit. Pago més, però tinc més intimitat. Prefereixo viure així, tot i que trobo a faltar els amics.","Use the imperfect for habits, a completed past for the move, present for now, and tot i que to balance advantages and disadvantages."]])
D=mock('Mock D · Work & services · Challenge', '''
OFERTA DE FEINA. Es necessita una persona per atendre el públic en un centre esportiu. L'horari és de tarda, de dilluns a dijous. Els divendres es treballarà al matí si hi ha alguna activitat especial. Cal enviar el currículum abans del dia 12. ~ Quin horari s'ofereix? ~ Tots els matins de dilluns a divendres. ~ Quatre tardes i alguns divendres al matí. ~ Cinc tardes cada setmana. ~ 1 ~ The regular schedule is four afternoons; Friday mornings depend on special events.
A causa de les obres, des de dilluns la línia 4 no pararà al carrer de la Font. Per agafar el bus, aneu a la plaça Nova. El recorregut habitual es recuperarà quan acabin les obres. ~ Què hauran de fer els usuaris? ~ Agafar el bus en una altra parada. ~ Canviar de línia a la plaça Nova. ~ Esperar que acabin les obres per agafar el bus. ~ 0 ~ The line still runs; only the stop changes temporarily.
La consulta mèdica obre fins a les vuit, però les extraccions de sang només es fan fins a les deu del matí. Els resultats es poden consultar per internet a partir de l'endemà. ~ Què permet el centre? ~ Fer una extracció a les set de la tarda. ~ Consultar els resultats el mateix dia. ~ Fer una extracció a primera hora del matí. ~ 2 ~ Només fins a les deu restricts blood tests; l'endemà means the following day.
CURS D'INFORMÀTICA. Les persones inscrites que no puguin venir a la primera sessió han d'avisar el centre. Si no ho fan, s'oferirà la plaça a una altra persona. No cal portar ordinador propi. ~ Qui pot perdre la plaça? ~ Qui no porta un ordinador de casa. ~ Qui falta a la primera classe sense avisar. ~ Qui avisa que no pot assistir-hi. ~ 1 ~ Failure to notify, not simply being absent, triggers loss of the place.
Per retornar un producte, presenteu el tiquet i l'embalatge original. Si l'heu comprat amb targeta, us tornarem els diners al mateix compte. Els productes rebaixats només es poden canviar per un altre article. ~ Què passa amb un producte rebaixat? ~ Es pot canviar per un altre producte. ~ Es pot retornar sense tiquet. ~ Es tornen els diners en efectiu. ~ 0 ~ Canviar is an exchange; only other products are offered for sale items.
La jornada de portes obertes comença a les nou. Les visites guiades es faran cada mitja hora fins a les dotze. Podeu visitar el centre pel vostre compte a la tarda, però no hi haurà ningú per explicar-vos les instal·lacions. ~ Què podran fer els visitants a la tarda? ~ Fer una visita guiada cada mitja hora. ~ Assistir només amb un guia. ~ Veure el centre sense guia. ~ 2 ~ Pel vostre compte = independently; afternoon visits are unguided.
Carla: M'han canviat el torn de demà. En lloc d'entrar a les vuit, entraré a les deu. Si encara necessites que et porti a l'estació, ara sí que puc fer-ho. ~ Què comunica la Carla? ~ Ara té temps per portar algú a l'estació. ~ Necessita que la portin a la feina. ~ Entrarà dues hores abans del previst. ~ 0 ~ En lloc de signals a replacement; the later shift frees time.
Pere: Ja he enviat la sol·licitud, però m'he adonat que no hi he adjuntat la còpia del títol. Em pots dir si cal tornar a enviar-ho tot o només el document que falta? ~ Què vol saber en Pere? ~ On pot obtenir un títol nou. ~ Si ha de repetir tota la tramesa. ~ Quan rebrà una resposta a la sol·licitud. ~ 1 ~ The uncertainty is whether to resend everything or the missing attachment alone.
Berta: Si passes pel taller, pregunta si la rentadora estarà a punt divendres. No la vagis a buscar encara, perquè no hi haurà ningú a casa per ajudar-te a pujar-la. ~ Què demana la Berta? ~ Que vagin a buscar la rentadora divendres. ~ Que portin la rentadora al taller. ~ Que preguntin quan estarà reparada, sense recollir-la encara. ~ 2 ~ Pregunta is the requested action; no la vagis a buscar forbids collection for now.
''','''
T'han concedit el dia lliure? ~ Sí, però l'hauré de recuperar la setmana vinent. ~ The answer confirms permission and adds a future obligation.
Et va bé fer el torn de tarda? ~ Millor el del matí, si pot ser. ~ Del matí refers to torn, an alternative shift.
Què li passa a la impressora? ~ S'ha quedat sense paper. ~ Què li passa asks about a problem.
Has dut les còpies del contracte? ~ Sí, les he deixat al calaix de l'esquerra. ~ Les refers to feminine plural copies.
Quan ens donaran els resultats? ~ Com a molt tard, dijous. ~ Com a molt tard means at the latest.
Podem ajornar la visita? ~ Sí, truca-hi i demana una altra hora. ~ Hi refers to the place to call; ajornar means postpone.
- ~ No, el torn acaba a les vuit. ~ -
- ~ El calaix és de fusta. ~ -
- ~ Dijous vaig anar al metge. ~ -
- ~ Em fa mal el braç esquerre. ~ -
''','''
Ha de signar aquí i posar la data a sota. Si vol enviar la carta amb justificant de recepció, li costarà una mica més, però podrà saber quan l'han lliurada. ~ ✉️ Correus ~ Sending a letter with proof of delivery points to the post office.
No se'l prengui en dejú. Amb un got d'aigua després de dinar n'hi ha prou. Si el dolor no passa, consulti el metge. ~ 💊 Farmàcia ~ Dosage advice suggests a pharmacy; consulti el metge is a recommendation, not the setting.
La reserva és per a tres nits, oi? L'habitació encara no està preparada, però poden deixar l'equipatge aquí i tornar a partir de les dues. ~ 🏨 Hotel ~ Room reservation and luggage storage identify a hotel.
Si li sembla bé, li tallaré una mica més els costats. El serrell el deixarem llarg, tal com m'ha demanat. ~ 💇 Perruqueria ~ Serrell means fringe/bangs and tallar els costats refers to hair.
- ~ 🏥 Centre mèdic ~ -
- ~ 🏦 Banc ~ -
- ~ 👗 Botiga de roba ~ -
- ~ 🛠️ Taller de reparacions ~ -
''','''
T'han confirmat la visita? | Sí, m'han ofert dimarts a les nou o dijous a les onze. Dimarts treballo, així que he agafat l'altra hora. ~ Quan té la visita? ~ Dijous a les 11 ~ Dimarts a les 9 ~ Dijous a les 9 ~ 0 ~ L'altra hora refers to Thursday at 11.
Què portes a la feina? | Avui no duc el portàtil. Només he agafat la carpeta de documents i l'entrepà. El carregador ja el tinc a l'oficina. ~ Què porta avui? ~ 💻 Portàtil i carregador ~ 📁 Carpeta i entrepà ~ 🔌 Carregador i carpeta ~ 1 ~ Només restricts the items brought today; the charger is already at work.
On és la sala de reunions? | No pugis a la segona planta. És al primer pis, just davant de l'ascensor, no al costat dels lavabos. ~ On és la sala? ~ Segon pis ~ Primer pis, al costat dels lavabos ~ Primer pis, davant de l'ascensor ~ 2 ~ Both the floor and position must match.
Quant has pagat pel curs? | Normalment costa vuitanta euros, però com que m'hi vaig apuntar abans de juny, me'n van descomptar vint. ~ Quant ha pagat? ~ 60 € ~ 80 € ~ 20 € ~ 0 ~ A 20-euro discount on 80 euros gives 60.
Què faràs després de plegar? | Primer aniré a la farmàcia, perquè tanca d'hora. Si encara tinc temps, passaré pel mercat abans de tornar a casa. ~ On anirà primer? ~ 🛒 Mercat ~ 💊 Farmàcia ~ 🏠 Casa ~ 1 ~ Primer explicitly establishes the order; the market is conditional.
Com és el nou company? | És força alt i duu barba curta. No porta ulleres com el seu germà. Avui duu una camisa de ratlles. ~ Quin company és? ~ Alt, amb ulleres i barba ~ Baix, sense barba ~ Alt, amb barba i sense ulleres ~ 2 ~ Do not transfer the brother's glasses to the colleague.
''',"Hola, Arnau. Has vist el correu del centre? El taller de primers auxilis es farà el dissabte 20. | Sí, però hi ha dos grups, oi? | Exacte. El del matí comença a dos quarts de deu i dura tres hores. El de la tarda comença a les quatre. | Jo volia anar-hi al matí, però m'han canviat el torn. M'apuntaré al de la tarda. | Recorda que cal portar el carnet del centre, encara que el taller sigui gratuït. | D'acord. La inscripció es tanca dilluns? | No, dimarts al migdia. Jo ja l'he feta. | Doncs hi trucaré demà a primera hora.",'''
El grup del matí acaba a dos quarts d'una. ~ V ~ 9:30 plus three hours is 12:30.
L'Arnau assistirà al grup que havia triat al principi. ~ F ~ He changes to the afternoon because of work.
Els participants han de pagar i portar el carnet. ~ F ~ They need a card, but the workshop is free.
La inscripció encara es pot fer dilluns. ~ V ~ It closes Tuesday at midday.
''',["CENTRE CÍVIC. Divendres 8, a les 18.30 h, reunió a la sala 2 per preparar activitats d'estiu. Busquem propostes per a joves i adults.","Hola! M'agradaria anar a la reunió però no conec gaire el centre. Què hi podríem proposar? Quedem abans? — Aina",["Proposa una activitat i justifica-la.","Digues a quina hora i en quin lloc us trobareu.","Proposa què fareu després."],"Hola, Aina! Jo proposaria un taller de cuina perquè és una bona manera de conèixer gent i aprendre receptes senzilles. Podem quedar a les sis i deu davant de l'entrada principal del centre. Després de la reunió, si et va bé, anirem a prendre un suc a la plaça. Fins divendres!"],[
["Descriu un company nou a la persona que l'ha de rebre a la feina.",['🧔','👓','👔','💼'],"És un home d'uns quaranta anys, alt i prim. Té els cabells foscos i una barba curta. Porta ulleres de muntura negra i normalment vesteix amb camisa i pantalons foscos. Avui durà una cartera. És la primera vegada que ve al centre.","Describe distinguishing features and usual clothing; use durà for expected future clothing."],
["Explica què va fer la Gemma ahir, abans i després de treballar.",['⏰','🚇','💻','🥗','📚','🏠'],"Ahir la Gemma es va llevar d'hora. Va anar a la feina amb metro i va treballar a l'ordinador tot el matí. Al migdia va menjar una amanida. Quan va plegar, va passar per la biblioteca i, finalment, va tornar a casa.","Use reflexive es va llevar, completed past forms and quan for sequence."],
["Abans treballaves de nit i ara treballes de dia. Explica com era la teva vida, quan vas canviar, per què, i compara els dos horaris.",['🌙💼','☀️💼'],"Abans treballava de nit i dormia durant el dia. Em costava veure els amics perquè teníem horaris diferents. Fa tres mesos vaig demanar un canvi de torn. Ara treballo de dia i a la tarda tinc temps lliure. Tot i que abans cobrava una mica més, prefereixo l'horari actual perquè descanso millor.","Contrast past routines, the change and present. Explain a trade-off and a preference."]])
E=mock('Mock E · Travel & leisure · Challenge', '''
EXCURSIÓ A LA MUNTANYA. El preu inclou l'autocar i el guia, però cadascú ha de portar el dinar. Si plou, la sortida es farà igualment, sempre que no hi hagi tempesta. En cas d'anul·lació, es tornaran els diners. ~ Quan es cancel·larà la sortida per motius de temps? ~ Sempre que plogui. ~ Si hi ha tempesta. ~ Si fa fred al matí. ~ 1 ~ Rain alone does not cancel the trip; a storm is the exception.
El museu tanca els dilluns, excepte quan són festius. L'entrada és gratuïta el primer diumenge de cada mes, però per visitar l'exposició temporal cal comprar un suplement. ~ El primer diumenge del mes... ~ es pot visitar l'exposició permanent sense pagar entrada. ~ totes les exposicions són gratuïtes. ~ el museu només obre si és festiu. ~ 0 ~ The extra charge applies to the temporary exhibition, not general admission.
S'ofereix una casa rural per a sis persones. Hi ha tres habitacions dobles. No s'accepten animals, tret dels gossos petits, amb avís previ. El jardí és d'ús exclusiu dels hostes. ~ A qui li pot interessar la casa? ~ A vuit amics amb un gat. ~ A una persona que vol compartir el jardí amb altres hostes. ~ A una família de sis amb un gos petit, si avisa abans. ~ 2 ~ Tret de introduces an exception; both the group size and pet rule must fit.
FESTA DEL BARRI. Els tiquets del sopar es vendran fins divendres a les botigues col·laboradores. Si en sobren, dissabte se'n podran comprar a la plaça, però no es faran reserves per telèfon. ~ Es podran comprar tiquets dissabte? ~ Sí, sempre que encara en quedin. ~ Sí, només per telèfon. ~ No, en cap cas. ~ 0 ~ Si en sobren makes Saturday sales conditional.
El tren directe cap a Vic de les nou no circularà aquest cap de setmana. Els viatgers poden agafar un tren fins a Granollers i continuar amb un autobús, sense haver de comprar cap altre bitllet. ~ Com podran arribar a Vic? ~ Amb dos trens directes. ~ Combinant tren i autobús amb el mateix bitllet. ~ Amb un autobús, pagant un bitllet nou. ~ 1 ~ Sense haver de comprar cap altre bitllet excludes an extra fare.
La piscina exterior obrirà quan acabi el curs escolar. Fins aleshores, els abonats poden utilitzar la coberta en el seu horari habitual. Els menors de dotze anys hi han d'anar acompanyats. ~ Què poden fer els abonats abans de l'estiu? ~ Nedar a l'exterior. ~ Deixar els menors de dotze anys sols. ~ Continuar fent servir la piscina coberta. ~ 2 ~ Fins aleshores means until then, and coberta is the indoor pool.
Jana: He vist que hi ha entrades per al concert de divendres, però només a la part de darrere. Si vols seure més a prop de l'escenari, hauríem d'anar-hi dissabte. Què prefereixes? ~ Què vol saber la Jana? ~ Si l'altre prefereix divendres amb seients més lluny o dissabte amb seients més a prop. ~ Si l'altre vol comprar dues entrades de divendres davant de l'escenari. ~ Si cal anul·lar el concert de dissabte. ~ 0 ~ The alternatives involve different dates and seat locations.
Pol: M'he endut la teva guia de la ciutat sense voler. Te la tornaré dilluns, però si la necessites abans, te la puc deixar a la recepció de l'hotel aquesta tarda. ~ Què ofereix en Pol? ~ Comprar una guia nova. ~ Deixar la guia abans de dilluns si cal. ~ Recollir la guia a l'hotel dilluns. ~ 1 ~ Te la puc deixar offers an earlier return, not collection.
Roc: No cal que em compris l'entrada, que ja en tinc una. Si encara no has comprat la teva, espera'm a la taquilla i hi entrarem junts. ~ Què demana en Roc? ~ Que li comprin una altra entrada. ~ Que entrin abans que arribi. ~ Que l'esperin a la taquilla si encara no tenen entrada. ~ 2 ~ Ja en tinc una means he already has one; the request is conditional.
''','''
Us heu apuntat a l'excursió? ~ Sí, però encara no hem fet el pagament. ~ The reply separates registration and payment.
Quant de temps trigarem a arribar-hi? ~ Si no hi ha trànsit, una hora i mitja. ~ Trigar asks about duration.
Et sap greu si canviem de restaurant? ~ Gens, el que havíem triat és massa car. ~ Gens means not at all.
On podem deixar les maletes? ~ A recepció, fins que l'habitació estigui a punt. ~ The answer provides storage location and duration.
Per què no vas pujar al cim? ~ Perquè em feia mal el genoll. ~ A reason for not reaching the summit.
Queden entrades per avui? ~ Només en queden dues, a l'última fila. ~ En replaces tickets and queden states remaining availability.
- ~ A la recepció hi treballa la meva cosina. ~ -
- ~ Vaig pagar trenta euros ahir. ~ -
- ~ Sí, el cim és molt alt. ~ -
- ~ La maleta és de color negre. ~ -
''','''
L'última sessió comença a tres quarts de deu. Si tenen el carnet jove, els podem aplicar un descompte, però han de triar els seients abans de pagar. ~ 🎬 Cinema ~ Session times and assigned seats suggest a cinema.
Per pujar, validin el bitllet al costat del conductor. La pròxima parada és a la plaça de l'Ajuntament. Si han de baixar, premin el botó. ~ 🚌 Autobús ~ The driver, validation and stop button identify a bus.
Els plats del dia són a la pissarra. El menú inclou les postres, però les begudes especials es paguen a part. Els portaré la carta de vins. ~ 🍽️ Restaurant ~ Menu, dessert and wine list identify a restaurant.
El recorregut comença a la sala de la dreta. No es poden fer fotos amb flaix. La visita de l'exposició dura aproximadament cinquanta minuts. ~ 🖼️ Museu ~ Exhibition rooms and flash photography rules identify a museum.
- ~ 🎭 Teatre ~ -
- ~ 🚉 Estació de tren ~ -
- ~ 🏨 Hotel ~ -
- ~ 🏟️ Centre esportiu ~ -
''','''
Què has reservat? | Volíem una habitació amb balcó i dos llits, però només en quedava una amb llit doble. Al final hem reservat la que té dos llits, sense balcó. ~ Quina habitació han reservat? ~ Dos llits i balcó ~ Dos llits sense balcó ~ Llit doble i balcó ~ 1 ~ Al final marks the actual booking, not the initial preference.
A quina hora surt l'autocar? | A dos quarts de vuit, però ens han dit que hi siguem un quart d'hora abans. ~ A quina hora hi han de ser? ~ 7.30 h ~ 7.45 h ~ 7.15 h ~ 2 ~ Departure is 7:30; arrival must be 15 minutes earlier.
Què t'emportes per si plou? | La jaqueta és impermeable, així que no duré paraigua. A la motxilla només hi posaré una ampolla d'aigua i el dinar. ~ Què farà servir si plou? ~ 🧥 Jaqueta ~ ☂️ Paraigua ~ 🎒 Motxilla ~ 0 ~ Impermeable means waterproof; the umbrella is explicitly excluded.
Com heu tornat del concert? | Vam perdre l'últim metro. Vam pensar d'agafar un taxi, però al final un amic ens va portar amb el seu cotxe. ~ Com van tornar? ~ 🚇 Metro ~ 🚗 Cotxe d'un amic ~ 🚕 Taxi ~ 1 ~ The final solution follows al final.
Què fareu després de visitar el museu? | Si no és massa tard, anirem a dinar. Abans, però, hem de passar per la llibreria a buscar un encàrrec. ~ Què faran primer en sortir del museu? ~ 🍴 Dinar ~ 🏨 Tornar a l'hotel ~ 📚 Anar a la llibreria ~ 2 ~ Abans, però introduces a task that precedes lunch.
On ens trobem? | A la sortida del metro que dona a la plaça, davant de la font. No a l'altra sortida, la que hi ha al costat del mercat. ~ On quedaran? ~ A la font de la plaça ~ Al mercat ~ Dins de l'estació ~ 0 ~ The specified exit is by the fountain, not the market.
''',"Hola, Biel. Encara vols venir a la sortida de diumenge? | Sí, però no sé si podré arribar a les vuit. El primer bus del meu barri passa a tres quarts de vuit. | No pateixis, han endarrerit la sortida mitja hora. Ara l'autocar surt a dos quarts de nou, des de la mateixa plaça. | Perfecte! Hem de portar el dinar? | No, aquest cop dinarem en un restaurant. El preu del menú no està inclòs en el bitllet de l'autocar. | D'acord. I la caminada serà llarga? | Unes dues hores, però si fa molta calor farem un recorregut més curt. | Molt bé. Em portaré aigua de tota manera.",'''
La sortida s'ha avançat mitja hora. ~ F ~ Endarrerit means delayed, not brought forward.
El primer autobús d'en Biel passa a les 7.45. ~ V ~ Tres quarts de vuit equals 7:45.
El dinar està inclòs en el preu del transport. ~ F ~ The menu is explicitly excluded from the bus fare.
La durada de la caminada pot canviar segons el temps. ~ V ~ A shorter route is planned if it is very hot.
''',["CLUB DE MUNTANYA. Dissabte 22, sortida a les 8.30 h des de la plaça Nova. Caminarem fins a un mirador. Porteu esmorzar i aigua. Es poden proposar activitats per a la tarda.","Ei! T'hi apuntes? No sé què podríem fer després de caminar. Podem quedar una mica abans? — Nil",["Proposa una activitat per a la tarda i explica per què.","Concreta l'hora i el lloc on quedareu.","Proposa una altra activitat junts en tornar."],"Hola, Nil! Sí, hi vindré. A la tarda podríem fer una visita guiada al poble perquè m'interessa conèixer-ne la història. Et va bé quedar a un quart de nou davant de la font de la plaça Nova? Quan tornem, podem anar a sopar a prop de casa. Fins dissabte!"],[
["Descriu una amiga que vindrà d'excursió a algú que no la coneix.",['👩‍🦱','🧢','🧥','🎒'],"És una noia de mitjana alçada, amb els cabells foscos i arrissats. Acostuma a dur una gorra i una jaqueta esportiva. Porta una motxilla gran. La reconeixeràs de seguida perquè la gorra és de color clar.","Mention distinctive features and typical clothes; use acostuma a and la reconeixeràs."],
["Explica què va fer en Martí el cap de setmana passat.",['🚆','🏘️','🖼️','🍽️','🌧️','🏠'],"Dissabte en Martí va agafar el tren per visitar un poble. Va passejar pels carrers i va entrar en un museu. Després va dinar en un restaurant. A la tarda va començar a ploure, així que va decidir tornar a casa una mica abans.","Use a reason connector, completed past and all six events."],
["Abans anaves de vacances a la platja i ara prefereixes la muntanya. Explica quan i per què vas canviar, compara els llocs i justifica la preferència.",['🏖️','⛰️'],"Abans anava a la platja cada estiu. M'agradava banyar-me, però hi havia molta gent. Fa dos anys uns amics em van convidar a la muntanya i vaig descobrir que m'agradava caminar. Ara hi vaig sovint. Fa menys calor i hi ha més tranquil·litat. Prefereixo la muntanya perquè puc descansar millor.","Use habitual imperfect, completed turning point and clear comparative forms."]])

F=mock('Mock F · Family & everyday decisions · Challenge', '''
ESCOLA DE MÚSICA. Les famílies poden sol·licitar una reducció de la quota si hi tenen més d'un fill inscrit. La reducció només s'aplica al segon fill i als següents. La matrícula s'ha de pagar sencera en tots els casos. ~ Una família amb dos fills inscrits... ~ paga menys matrícula per tots dos. ~ té una reducció de quota per al segon fill. ~ no ha de pagar la quota del primer. ~ 1 ~ Quota and matrícula are different charges; the discount starts with the second child.
El mercat de productes locals es farà a la plaça si fa bon temps. Si plou, es traslladarà al pavelló, però mantindrà el mateix horari. Els tallers infantils, en canvi, només es faran a l'aire lliure. ~ Si plou... ~ el mercat canviarà de lloc, però no d'hora. ~ el mercat es cancel·larà completament. ~ els tallers es faran al pavelló. ~ 0 ~ Mantindrà el mateix horari means the schedule stays unchanged; workshops have a different rule.
Venc un cotxet de nadó en bon estat. Inclou la capota per a la pluja, però no la cadireta del cotxe. Es pot venir a veure al vespre. Si el veniu a buscar vosaltres, us faré una rebaixa. ~ Qui obtindrà un descompte? ~ Qui compri també la cadireta. ~ Qui vingui a veure'l al matí. ~ Qui reculli el cotxet personalment. ~ 2 ~ Venir a buscar means collect, not just view.
CASAL D'ESTIU. L'horari habitual acaba a les quatre. Les famílies que necessitin recollir els infants més tard poden demanar el servei fins a les cinc, amb un cost addicional. Cal avisar amb un dia d'antelació. ~ Quina condició té el servei de tarda? ~ S'ha de demanar abans i pagar un suplement. ~ És gratuït per a totes les famílies. ~ Es pot demanar el mateix dia sense avisar. ~ 0 ~ Antelació means advance notice, and cost addicional is an extra fee.
Si voleu encarregar un pastís per al cap de setmana, feu-ho abans de dijous a la tarda. Els pastissos petits que ja tenim fets es poden comprar sense encàrrec, mentre n'hi hagi. ~ Què es pot comprar sense reservar? ~ Qualsevol pastís gran personalitzat. ~ Un pastís petit si encara en queda. ~ Només els pastissos encarregats dijous. ~ 1 ~ Mentre n'hi hagi means while stocks last.
El centre ofereix classes de natació per a adults. No cal saber nedar, però el grup avançat és per a persones que ja poden fer dues piscines seguides. Si no sabeu quin nivell teniu, podeu fer una prova gratuïta. ~ Qui pot assistir al centre? ~ Només persones amb experiència. ~ Només persones que ja fan dues piscines. ~ També persones que encara no saben nedar. ~ 2 ~ The advanced group has requirements, but the centre accepts beginners.
Irene: La mare m'ha dit que vindrà a dinar, però no es quedarà a sopar. Si encara no has anat a comprar, no agafis tant de menjar com havíem pensat. ~ Què demana la Irene? ~ Que comprin menys menjar si encara poden canviar la compra. ~ Que preparin un sopar més gran. ~ Que cancel·lin el dinar. ~ 0 ~ No agafis tant means buy less; the lunch is still happening.
Jan: Ja he portat les sabates del nen a arreglar. No les podrem recollir fins dijous. Si plou demà, que es posi les botes que té a l'armari. ~ Què proposa en Jan per a demà? ~ Recollir les sabates abans de dijous. ~ Fer servir les botes si plou. ~ Comprar unes botes noves. ~ 1 ~ Que es posi is a suggestion for the child, using existing boots.
Emma: He canviat la cita del metge del pare perquè coincidia amb la teva classe. Ara és a les cinc, però si et va malament, digues-m'ho avui i miraré de canviar-la un altre cop. ~ Què espera saber l'Emma? ~ Si l'altre assistirà a la classe del pare. ~ Si el metge ha cancel·lat la cita. ~ Si la nova hora també és un problema. ~ 2 ~ Si et va malament asks whether the new appointment time is inconvenient.
''','''
Has fet l'encàrrec del pastís? ~ Encara no, però el faré abans de plegar. ~ The action remains unfinished.
Quantes cadires més necessitem? ~ Amb dues més ja en tindrem prou. ~ Prou means enough; en refers to chairs.
Et molesta si porto el nen a casa teva? ~ No gens, li prepararé el berenar. ~ The speaker grants permission.
On has desat la roba d'hivern? ~ A la caixa que hi ha damunt de l'armari. ~ The answer gives a specific storage location.
Per què has arribat tan tard? ~ Perquè he hagut de passar pel CAP. ~ He hagut de expresses a past necessity.
I si convidem també els veïns? ~ Bona idea, però els hem d'avisar avui. ~ An accepted proposal with a condition.
- ~ Sí, el nen ja ha berenat. ~ -
- ~ El pastís és de xocolata. ~ -
- ~ A l'armari no hi cap res més. ~ -
- ~ El CAP tanca a les vuit. ~ -
''','''
Aquesta capsa pesa gairebé dos quilos. Si vol que arribi demà, ha de triar el servei urgent. Si no li corre pressa, el normal és més econòmic. ~ ✉️ Correus ~ Shipping weight, urgency and delivery options point to the post office.
Les taronges són de suc. Si en vol per menjar, li recomano les de l'altra caixa. Les pot tastar abans de comprar-ne un quilo. ~ 🍊 Fruiteria ~ The seller distinguishes juice oranges from eating oranges.
Obri una mica més la boca. No li faré cap tractament avui; primer mirarem com té les genives i li faré una radiografia. ~ 🦷 Dentista ~ Examination of gums and an X-ray indicate a dentist.
Si el nen encara no sap nedar, li deixarem una armilla. Els vestidors són al final del passadís i cal dutxar-se abans d'entrar a l'aigua. ~ 🏊 Piscina ~ Swimming equipment, changing rooms and shower rules identify a pool.
- ~ 🏥 Centre mèdic ~ -
- ~ 🛒 Supermercat ~ -
- ~ 🏫 Escola ~ -
- ~ 🚉 Estació de tren ~ -
''','''
Quina motxilla has triat? | La de ratlles m'agradava, però era massa petita. La llisa de color verd era més gran, així que m'he quedat aquesta. ~ Quina ha comprat? ~ Petita i de ratlles ~ Verda i llisa ~ Gran i de ratlles ~ 1 ~ Aquesta refers to the green plain backpack, the final choice.
On és el pastís? | L'he tret de la nevera perquè no estigui tan fred. Ara és damunt del marbre, al costat de la fruita, no a la taula. ~ On és el pastís? ~ 🧊 A la nevera ~ 🍽️ A la taula ~ 🍎 Al marbre, al costat de la fruita ~ 2 ~ The cake has been taken out and placed on the kitchen counter.
Quan arriba la teva mare? | Havia d'arribar a les sis i deu, però el tren porta vint minuts de retard. ~ A quina hora arribarà, si el retard no canvia? ~ 6.30 h ~ 6.10 h ~ 5.50 h ~ 0 ~ Add 20 minutes to the scheduled 6:10 arrival.
Què has fet aquest matí? | Primer he comprat pa. Després he recollit el nen i, quan hem arribat a casa, hem preparat el dinar. ~ Què ha fet després de comprar pa? ~ 🍲 Preparar el dinar ~ 🧒 Recollir el nen ~ 🏠 Tornar a casa ~ 1 ~ Després identifies the immediate next action.
Què ha dit la mestra? | Que no cal que portem llibres demà, però sí una carpeta buida i un llapis. Les tisores ja les tenen a classe. ~ Què han de portar? ~ 📚 Llibres i tisores ~ ✂️ Tisores i carpeta ~ 📁 Carpeta i llapis ~ 2 ~ Però sí introduces the required items; scissors are already available.
Com és la dona que vindrà? | És més baixa que la seva germana i té els cabells llargs. Avui duu ulleres, però normalment no en porta. ~ Com la reconeixeran avui? ~ Baixa, cabells llargs i ulleres ~ Alta, cabells llargs i ulleres ~ Baixa, cabells curts i sense ulleres ~ 0 ~ Today she wears glasses even though she does not usually wear them.
''',"Ei, Clara, has rebut el missatge de l'escola sobre la festa de dissabte? | Sí. Havia de començar a les onze, però com que al matí hi haurà un partit al pati, la faran a les dotze. | D'acord. Hem de portar alguna cosa per menjar? | Els de la nostra classe hem de portar begudes. El menjar el preparen els altres grups. | Doncs compraré suc divendres. Quedem a l'entrada a tres quarts de dotze? | Em va bé. Ah, recorda que els nens han de portar una samarreta blanca per a l'activitat, però els adults poden vestir com vulguin. | Perfecte. Després, si els nens no estan cansats, podem anar al parc.",'''
La festa començarà una hora més tard del que s'havia anunciat. ~ V ~ The time changes from 11 to 12.
La classe de la Clara ha de portar menjar i begudes. ~ F ~ Their class brings drinks; other groups prepare food.
Queden a les 12.45. ~ F ~ Tres quarts de dotze is 11:45.
La roba blanca és un requisit només per als nens. ~ V ~ Adults can wear what they want.
''',["AFA. Reunió el 19 de maig a les 17.30 h a la biblioteca de l'escola. Parlarem de la festa de final de curs. Podeu proposar jocs i activitats per a totes les edats.","Hola! Tens alguna idea per a la festa? Jo puc arribar una mica abans. Quedem? — Mar",["Proposa una activitat i explica per què és adequada.","Digues quan i on us trobareu.","Proposa alguna cosa per fer després de la reunió."],"Hola, Mar! Podríem organitzar una gimcana al pati perquè hi poden participar nens i adults. Et va bé quedar a un quart de sis davant de la porta principal de l'escola? Després de la reunió, si no es fa massa tard, podem anar a berenar amb els nens. Fins aviat!"],[
["Descriu un familiar a la persona que l'ha de recollir a l'aeroport.",['👨‍🦳','🧔','🧥','🧳'],"És un home gran, de mitjana alçada, amb els cabells grisos i barba. Sol portar una jaqueta fosca i uns pantalons còmodes. Avui durà una maleta petita. És fàcil de reconèixer perquè porta la barba força llarga.","Distinguish permanent traits from today's luggage and clothing."],
["Explica què va fer la Laura diumenge passat amb la família.",['🥐','🛒','🍳','🍽️','🌳','🏠'],"Diumenge la Laura va anar al forn a comprar pa i després va passar pel mercat. Quan va arribar a casa, va preparar el dinar. Al migdia va menjar amb la família. A la tarda van sortir a passejar pel parc i van tornar abans de sopar.","Use subject changes correctly: Laura va, the family van. Link events naturally."],
["Abans menjaves sovint fora de casa i ara cuines a casa. Explica com era abans, quan i per què vas canviar, compara les dues situacions i digues què prefereixes.",['🍽️🏙️','🍳🏠'],"Abans dinava fora gairebé cada dia perquè treballava lluny de casa. Era còmode, però gastava molts diners. Fa sis mesos vaig canviar de feina i ara tinc més temps per cuinar. Menjo més verdura i estalvio diners, tot i que he de fer la compra. Prefereixo cuinar a casa perquè puc triar què menjo.","Use the imperfect, the completed change, current habits, comparisons and a reason."]])

NEW_MOCKS=[C,D,E,F]

async def main():
    original=SOURCE.read_text(encoding='utf-8')
    start=original.index('const DATA=')+len('const DATA=')
    data, end=json.JSONDecoder().raw_decode(original[start:])
    if len(data)<2: raise RuntimeError('Original mocks A and B not found')
    # Retain previously generated neural recordings, including progress indices.
    neural='Neural Catalan audio' in original
    existing={m['name']:m for m in data[2:]}
    data=data[:2]+[existing.get(m['name'],m) for m in NEW_MOCKS]
    count=0
    for mi, mock in enumerate(data):
        if neural and all(x.get('audio') for k in ('locationAudio','detailAudio') for x in mock[k]) and mock.get('dialogueAudio') and mock['writing'].get('audio') and all(len(x)>4 and x[4] for x in mock['speaking']):
            print(f'Keeping existing neural tracks: {mock["name"]}',flush=True)
            continue
        for group in ('locationAudio','detailAudio'):
            for i,item in enumerate(mock[group]):
                item['audio']=await clip(item['script'], (mi+i)%2)
                count+=1; print(f'{count}: {mock["name"]} {group} {i+1}',flush=True)
        mock['dialogueAudio']=await clip(mock['dialogue'],mi%2)
        count+=1; print(f'{count}: dialogue',flush=True)
        for i,item in enumerate(mock['speaking']):
            a=await clip(item[2],(mi+i)%2)
            if len(item)>4: item[4]=a
            else: item.append(a)
            count+=1; print(f'{count}: speaking {i+1}',flush=True)
        mock['writing']['audio']=await clip(mock['writing']['model'],mi%2)
        count+=1; print(f'{count}: writing',flush=True)
    result=original[:start]+json.dumps(data,ensure_ascii=False,separators=(',',':')).replace('</','<\\/')+original[start+end:]
    result=result.replace('Array.isArray(saved)&&saved.length===2?saved:[fresh(),fresh()]','DATA.map((_,i)=>Array.isArray(saved)&&saved[i]?saved[i]:fresh())')
    if 'DATA.map((_,i)=>Array.isArray(saved)' not in result: raise RuntimeError('Progress state patch not applied')
    result=result.replace('two original full-length mocks','six original full-length mocks (A–B standard, C–F upper-A2 challenge)')
    result=result.replace('5. Take Mock B under timed conditions.','5. Take Mock B under timed conditions, then try the more demanding Mocks C–F.')
    if not neural:
        panel=f'''<div class="panel"><h3>Neural Catalan audio</h3><p>These original mock recordings use synthetic Catalan voices (Joana and Enric). Dialogues alternate speakers. For authentic exam listening, use the official CPNL recording with its own question booklet, not these mock questions.</p><p><a href="{OFFICIAL}" target="_blank" rel="noopener">Official B3 exam audio (MP3)</a> · <a href="{MATERIALS}" target="_blank" rel="noopener">Official exam booklet and answer key</a></p></div>'''
        target="function listening(){return section(5,"
        if target not in result: raise RuntimeError('Listening section not found')
        result=result.replace(target,"function listening(){return `"+panel+"`+section(5,",1)
    OUT.parent.mkdir(exist_ok=True)
    OUT.write_text(result,encoding='utf-8')
    print(f'Created {OUT} with six mocks, {count} new tracks',flush=True)

if __name__=='__main__': asyncio.run(main())
