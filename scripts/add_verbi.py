#!/usr/bin/env python3
"""Aggiunge a knowledge.json -> verbi le coniugazioni che mancano: i verbi del
corso e quelli che compaiono in frasi, dialoghi e letture.

Le forme vengono dal verbs.csv di OpenRussian (cartella in OPENRUSSIAN_DIR) e
sono ricontrollate con pymorphy3; i pochi verbi che li' non ci sono si generano
con pymorphy3. Idempotente: un verbo gia' presente non si tocca (ne' il suo id).

    OPENRUSSIAN_DIR=... python scripts/add_verbi.py
"""
import csv, json, os, re, sys
import pymorphy3

RADICE = os.path.join(os.path.dirname(os.path.abspath(__file__)), '..')
M = pymorphy3.MorphAnalyzer()

# ---------------- categorie (chi non e' elencato va in «azioni») ----------------
CATEGORIE = {
 'fondamentali': 'уметь стать смочь иметь являться бывать оказаться остаться оставаться становиться',
 'comunicazione': '''разговаривать спорить ссориться ответить спросить сообщить сообщать отправить получить получать
  обсуждать обсудить предлагать предложить объяснить объяснять напомнить пообещать посоветовать признаться подтвердить
  подтверждать подчёркивать упоминать упоминаться заявить заявлять поздравить прощать простить угощать извинить извиниться
  жаловаться пожаловаться перезвонить передать передавать пригласить договориться договариваться написать записать
  подписать переписать описать дописать показать показывать рассказать заказать заказывать отказаться отказываться
  подсказать подсказывать уговаривать уговорить поговорить крикнуть закричать представиться называть назвать
  повторить уточнить рекомендовать переписываться переписывать записывать подписывать зачитать дочитать говориться
  произносить переслать прислать послать посылать высылать отправлять позвать здороваться пошутить объявить
  поспорить разговориться кликнуть познакомить познакомиться перевести писаться читаться зваться просить''',
 'mente': '''понять забывать забыть решить выучить изучать изучаться запоминать запомнить запомниться вспомнить
  интересоваться сравнивать посчитать умножить разделить проверить исправить узнать заметить замечать рассмотреть
  ожидать подумать предпочитать предоставить считаться ошибиться прочитать прочесть перечитать почитать ведать
  представить вериться планировать разрешить зависеть требовать требоваться''',
 'sensi': 'посмотреть увидеть услышать выглядеть блестеть пахнуть свистеть казаться показаться темнеть светать',
 'sentimenti': '''нравиться понравиться чувствовать волноваться беспокоиться беспокоить влюбиться улыбаться улыбнуться
  нервничать гордиться заботиться обижаться завидовать желать соскучиться испугаться испугать пугать удивить удивляться
  удивиться удивлять тревожить печалить почувствовать стараться заплакать засмеяться рассердиться успокоиться вдохновить
  впечатлять обожать жалеть дружить хотеться волновать побледнеть молодеть томить мириться помириться''',
 'quotidiano': '''платить стоить уставать устать встать сесть отдохнуть жениться пожениться развестись воспитывать
  добавить добавлять нарезать перемешать посолить взвесить зарядить нажать установить открыть сохранить удалить сломаться
  зависнуть перезагрузить заменить экономить сортировать высыпаться выспаться питаться заболеть выздороветь выздоравливать
  заработать убрать заполнить расписаться гуглить погуглить скачать зарегистрироваться зарегистрировать копить переплатить
  сэкономить простудиться ложиться поспать проспать позавтракать пообедать одеться одевать раздеть примерить померить
  купаться умывать помыть брить разуваться приготовить сварить пожарить испечь печь кипеть поперчить угощаться
  лечиться поправляться пристегнуться проснуться заснуть спаться просыпать выпить выпивать попить доесть покурить закурить
  переезжать переехать поступать поступить окончить оканчивать сдавать сдать прожить пожить родить рождаться умирать умереть''',
 'movimento': '''бегать летать уйти войти выйти подойти дойти зайти перейти пройти возить водить принести привезти привести
  отнести вернуться заходить отойти обойти сойти заехать подъехать объехать ползти ползать лезть бродить гнать катить тащить
  добраться отправиться отправляться подняться спуститься прилететь улететь доехать уезжать приносить подходить подъезжать
  убежать лазить брести гонять катать таскать прилетать улетать залетать вылетать выбежать съехать въехать въезжать выехать
  выезжать отъехать проехать унести увезти увести отвезти отвести привозить приводить относить выносить вынести входить
  выходить приезжать доходить полететь побежать полезть проходить съездить езжать двигаться переезжать спешить отставать
  упасть прыгнуть повести возвращать вытащить''',
 'svago': '''плавать кататься тренироваться качаться выиграть проиграть сфотографировать выложить подписаться погулять
  посидеть гулять сыграть спеть нарисовать загадывать загадать голосовать увлекаться практиковаться практиковать''',
}
CAT = {w: c for c, s in CATEGORIE.items() for w in s.split()}

# ------------- verbi fuori dal corso: traduzione (quella del corso vale) -------------
EXTRA = '''
извинить=scusare
закрывать=chiudere
получать=ricevere
задать=dare (un compito), porre
послать=mandare
подумать=pensarci, pensare un po'
зависеть=dipendere
предпочитать=preferire
улучшить=migliorare
цвести=fiorire
заблудиться=perdersi
отправляться=partire
одевать=vestire (qualcuno)
родить=partorire
зваться=chiamarsi
езжать=andare (con un mezzo)
прислать=mandare (a chi parla)
выздоравливать=guarire
беспокоить=disturbare, preoccupare
примерить=provarsi (un vestito)
пожаловать=venire in visita
угощаться=servirsi (a tavola)
закрываться=chiudersi
приготовить=preparare, cucinare
потеряться=perdersi, smarrirsi
доехать=arrivare (con un mezzo)
занимать=occupare
купаться=fare il bagno
бить=battere, picchiare
загадывать=esprimere (un desiderio)
длиться=durare
уезжать=partire, andarsene
приносить=portare (a mano)
задувать=spegnere soffiando
выловить=pescare, tirare fuori dall'acqua
иметь=avere
познаваться=riconoscersi, rivelarsi
посеять=seminare
пожать=mietere, raccogliere
откладывать=rimandare
течь=scorrere, perdere
отмерить=misurare
довести=condurre fino a
подавать=porgere, servire
откликнуться=rispondere (a un richiamo)
попить=bere un po'
присесть=sedersi un momento
разуваться=togliersi le scarpe
морить=sterminare
дуть=soffiare
померить=provare, misurare
требовать=esigere, richiedere
возвращать=restituire
умывать=lavare (il viso)
брить=radere
изучаться=studiarsi, essere studiato
заканчиваться=finire, terminare
продолжаться=continuare, durare
наделать=combinare (guai)
поделать=farci (qualcosa)
прописать=prescrivere
заговорить=mettersi a parlare
побрать=prendersi
позавтракать=fare colazione
одеться=vestirsi
поработать=lavorare un po'
дождаться=riuscire ad aspettare
пообедать=pranzare
проводить=passare (il tempo), accompagnare
проснуться=svegliarsi
побежать=mettersi a correre
выпивать=bere (alcolici)
научить=insegnare
выпить=bere
позвать=chiamare
ошибиться=sbagliarsi
договариваться=mettersi d'accordo
выходить=uscire
лечиться=curarsi
полететь=volare, partire in volo
приезжать=arrivare (con un mezzo)
въехать=entrare (con un mezzo)
выехать=uscire, partire (con un mezzo)
входить=entrare
въезжать=entrare (con un mezzo)
выезжать=uscire, partire (con un mezzo)
отъехать=allontanarsi (con un mezzo)
проехать=passare, percorrere (con un mezzo)
переслать=inoltrare
унести=portare via
увезти=portare via (con un mezzo)
увести=condurre via
отвезти=portare (con un mezzo)
отвести=accompagnare (a piedi)
привозить=portare (con un mezzo)
приводить=portare, condurre qui
относить=portare (a qualcuno)
задерживаться=trattenersi, fare tardi
посадить=piantare, far sedere
съездить=fare un salto (con un mezzo)
снять=togliere; affittare; fotografare
помыть=lavare
выносить=portare fuori; sopportare
вынести=portare fuori; sopportare
печь=cuocere al forno
сварить=lessare, cuocere
пожарить=friggere, arrostire
кончиться=finire
кипеть=bollire
практиковаться=esercitarsi
практиковать=praticare
переводиться=trasferirsi; essere tradotto
запомнить=memorizzare, ricordare
перевести=tradurre, trasferire
произносить=pronunciare
подарить=regalare
отменить=annullare
уставать=stancarsi
требоваться=occorrere, servire
высылать=spedire
направлять=dirigere, indirizzare
отправлять=spedire, inviare
обсудить=discutere
успевать=fare in tempo
кончить=finire
прочесть=leggere
покурить=fumare una sigaretta
закурить=accendersi una sigaretta
познакомить=far conoscere, presentare
составить=comporre, ammontare a
повысить=alzare, promuovere
закончиться=concludersi
начаться=cominciare
увеличиться=aumentare
уменьшиться=diminuire
повыситься=alzarsi, salire
снизиться=abbassarsi, calare
скачивать=scaricare
зарегистрировать=registrare
подорожать=rincarare
измениться=cambiare, mutare
повышать=alzare, aumentare
пропасть=sparire
засмеяться=scoppiare a ridere
считаться=essere considerato
проходить=passare, attraversare
голосовать=votare
выступить=intervenire, esibirsi
заявлять=dichiarare
состоять=consistere, essere composto
задавать=dare (compiti), fare (domande)
заплакать=scoppiare a piangere
оказать=prestare, fornire
погаснуть=spegnersi
зазвонить=mettersi a suonare
почитать=leggere un po'
разговориться=mettersi a chiacchierare
рождаться=nascere
оканчивать=finire (gli studi)
умирать=morire
основать=fondare
распасться=disgregarsi, sciogliersi
волновать=agitare, preoccupare
пошутить=scherzare
приходиться=dovere (impersonale: мне приходится)
прийтись=dover (impersonale: мне пришлось)
заплатить=pagare
передавать=trasmettere, passare
смочь=potere, riuscire
граничить=confinare
разводить=allevare; divorziare
оформлять=compilare, allestire
соединять=unire, collegare
пересекать=attraversare
загадать=esprimere (un desiderio)
сжигать=bruciare
здороваться=salutare
постучать=bussare
появляться=apparire, comparire
испечь=cuocere al forno
погодить=aspettare un attimo
сыграть=giocare, suonare
разбиться=rompersi
переписывать=ricopiare, riscrivere
сохранять=conservare, salvare
удалять=cancellare, rimuovere
загружаться=caricarsi, avviarsi
нарисовать=disegnare
заменять=sostituire
прожить=vivere (per un periodo)
писаться=scriversi
выспаться=farsi una bella dormita
поправляться=rimettersi, guarire
записаться=iscriversi, prenotarsi
порезать=tagliare
добиваться=cercare di ottenere
запрещать=vietare
посылать=mandare
видеться=vedersi
обнять=abbracciare
представлять=immaginare, rappresentare
остывать=raffreddarsi
доходить=arrivare fino a
полезть=arrampicarsi, infilarsi
починить=riparare
свистнуть=fischiare
убить=uccidere
убивать=uccidere
спеть=cantare
вытащить=tirare fuori
лаять=abbaiare
помириться=fare pace
дочитать=finire di leggere
выписать=trascrivere, prescrivere
переделать=rifare
доделать=finire di fare
записывать=annotare
подписывать=firmare
зачитать=leggere ad alta voce
показывать=mostrare
заказывать=ordinare, prenotare
забирать=prendere, ritirare
отказываться=rifiutare
спасти=salvare
удивлять=stupire
открыться=aprirsi
молодеть=ringiovanire
вертеть=girare, rigirare
сосать=succhiare
трясти=scuotere
бывать=capitare, andare spesso
пожить=vivere per un po'
обратиться=rivolgersi
предоставить=concedere, fornire
затруднить=disturbare, mettere in difficoltà
подсказывать=suggerire
пожаловаться=lamentarsi
кликнуть=cliccare
показаться=sembrare, mostrarsi
уступать=cedere
раздеть=spogliare
проспать=non sentire la sveglia
схватить=afferrare
выбежать=correre fuori
съехать=scendere (con un mezzo)
подходить=avvicinarsi; andare bene
подъезжать=avvicinarsi (con un mezzo)
убежать=scappare
лазить=arrampicarsi
брести=trascinarsi, vagare
гонять=far correre
катать=far girare, portare a spasso
таскать=trascinare, portare in giro
прилетать=arrivare in volo
улетать=volare via
доесть=finire di mangiare
залетать=entrare volando
вылетать=partire in volo
замечать=notare
жалеть=compatire, rimpiangere
спаться=aver voglia di dormire (impersonale)
удаться=riuscire (impersonale: мне удалось)
вериться=riuscire a credere (impersonale)
светать=far giorno
хватить=bastare (impersonale: мне хватит)
удалиться=allontanarsi
сдаваться=arrendersi
изменить=cambiare; tradire
вложить=investire, inserire
подтверждать=confermare
сотрудничать=collaborare
заключить=concludere (un contratto)
говориться=dirsi
упоминаться=essere menzionato
получаться=riuscire, venire
разрешить=permettere
увлекаться=appassionarsi
представить=immaginare, presentare
произвести=produrre
поверить=credere
впечатлять=impressionare
позволить=permettere
согласиться=accettare, essere d'accordo
занять=occupare; prendere in prestito
возникнуть=sorgere
повести=condurre
гарантироваться=essere garantito
заслуживать=meritare
объявить=annunciare
успокоиться=calmarsi
рассердиться=arrabbiarsi
закричать=mettersi a gridare
пугать=spaventare
испугать=spaventare
обожать=adorare
удивиться=stupirsi
вдохновить=ispirare
угаснуть=spegnersi
томить=tormentare
обслуживать=servire (i clienti)
обслужить=servire (un cliente)
обняться=abbracciarsi
служить=prestare servizio
побледнеть=impallidire
съёжиться=rannicchiarsi
отвернуться=voltarsi dall'altra parte
подать=porgere, presentare
оставаться=rimanere
переставать=smettere
оставлять=lasciare
послушать=ascoltare
менять=cambiare
планировать=pianificare
присниться=apparire in sogno
читаться=leggersi
поспорить=discutere, scommettere
аукнуться=ripercuotersi
пристегнуться=allacciarsi la cintura
поперчить=pepare
погуглить=cercare su Google
холодать=rinfrescare, far più freddo
'''

IMPERSONALI = {'приходиться', 'прийтись', 'хотеться', 'спаться', 'вериться', 'светать', 'холодать', 'удаться', 'темнеть', 'хватить'}
# forme del corso che non sono l'infinito del dizionario
INFINITO = {'приходится': 'приходиться', 'хочется': 'хотеться'}
SENZA_IMPERATIVO = {'хотеть', 'мочь', 'смочь', 'видеть', 'увидеть', 'слышать', 'услышать', 'нравиться',
                    'стоить', 'казаться', 'пахнуть', 'весить', 'катить', 'зависеть', 'упоминаться', 'говориться', 'писаться', 'читаться', 'изучаться',
                    'гарантироваться', 'познаваться', 'требоваться', 'продаваться', 'строиться', 'длиться', 'являться', 'случиться', 'произойти', 'происходить',
                    'состояться'} | IMPERSONALI
IRREGOLARI = re.compile(r'(идти|йти|ехать|бежать|^дать|дать(ся)?|хотеть|есть|^быть)(ся)?$')
# Errori del verbs.csv (o omografi presi male), corretti a mano
CORREZIONI = {
    'высыпаться': {'presfut': 'высыпаюсь высыпаешься высыпается высыпаемся высыпаетесь высыпаются', 'imp': 'высыпайся высыпайтесь'},
    'двигаться': {'presfut': 'двигаюсь двигаешься двигается двигаемся двигаетесь двигаются', 'imp': 'двигайся двигайтесь'},
    'заехать': {'imp': 'заезжай заезжайте'},
    'подъехать': {'imp': 'подъезжай подъезжайте'},
    'доехать': {'imp': 'доезжай доезжайте'},
    'съехать': {'imp': 'съезжай съезжайте'},
    'отъехать': {'imp': 'отъезжай отъезжайте'},
    'соскучиться': {'presfut': 'соскучусь соскучишься соскучится соскучимся соскучитесь соскучатся'},
    'беспокоить': {'imp': 'беспокой беспокойте'},
    'пожать': {'presfut': 'пожну пожнёшь пожнёт пожнём пожнёте пожнут', 'imp': 'пожни пожните'},
    'дождаться': {'presfut': 'дождусь дождёшься дождётся дождёмся дождётесь дождутся', 'imp': 'дождись дождитесь'},
    'оказать': {'presfut': 'окажу окажешь окажет окажем окажете окажут', 'imp': 'окажи окажите'},
    'полезть': {'imp': 'полезай полезайте'},
    'спеть': {'presfut': 'спою споёшь споёт споём споёте споют', 'imp': 'спой спойте'},
    'вытащить': {'imp': 'вытащи вытащите'},
    'нарезать': {'aspetto': 'pf', 'presfut': 'нарежу нарежешь нарежет нарежем нарежете нарежут',
                 'past': 'нарезал нарезала нарезало нарезали', 'imp': 'нарежь нарежьте'},
    'пахнуть': {'aspetto': 'impf', 'presfut': 'пахну пахнешь пахнет пахнем пахнете пахнут', 'past': 'пах пахла пахло пахли'},
    'спешить': {'aspetto': 'impf', 'presfut': 'спешу спешишь спешит спешим спешите спешат', 'imp': 'спеши спешите'},
    'хотеться': {'aspetto': 'impf', 'presfut': 'хочусь хочешься хочется хочется хочется хочется'},
    'спаться': {'aspetto': 'impf'},
    'вериться': {'aspetto': 'impf'},
    'светать': {'aspetto': 'impf'},
    'переводиться': {'aspetto': 'impf', 'presfut': 'перевожусь переводишься переводится переводимся переводитесь переводятся',
                     'imp': 'переводись переводитесь'},
}

PERSONE = [('1per', 'sing'), ('2per', 'sing'), ('3per', 'sing'), ('1per', 'plur'), ('2per', 'plur'), ('3per', 'plur')]
AUSILIARE = ['буду', 'будешь', 'будет', 'будем', 'будете', 'будут']

def nudo(s): return s.replace('\u0301', '').lower()
def yo(s): return s.replace('ё', 'е')
def pulisci(cella): return re.split(r'[,;/(]', cella or '')[0].replace("'", '').strip()

TR = dict(zip('абвгдежзийклмнопрстуфхцчшщъыьэюя',
    ['a','b','v','g','d','e','ž','z','i','j','k','l','m','n','o','p','r','s','t','u','f','x','c','č','š','šč','ʺ','y','ʹ','è','ju','ja']))
TR['ё'] = 'ë'
def translit(accentata):
    out = ''
    for c in accentata:
        if c == "'":
            if out: out = out[:-1] + {'a':'á','e':'é','i':'í','o':'ó','u':'ú','y':'ý','è':'è','ë':'ë'}.get(out[-1], out[-1])
        else: out += TR.get(c, c)
    return out

def lessema(inf):
    for p in M.parse(inf):
        if p.tag.POS == 'INFN' and yo(p.normal_form) == yo(inf): return p
    return None

def forme_pymorphy(inf):
    """Forme generate: per i verbi che OpenRussian non ha."""
    p = lessema(inf)
    if not p: return None
    perf = p.tag.aspect == 'perf'
    def f(*g):
        r = p.inflect(set(g))
        return r.word if r else ''
    tempo = 'futr' if perf else 'pres'
    presfut = [f('VERB', tempo, a, n, 'indc') for a, n in PERSONE]
    past = [f('VERB', 'past', g, 'sing') for g in ('masc', 'femn', 'neut')] + [f('VERB', 'past', 'plur')]
    imp = [f('VERB', 'impr', 'sing', 'excl'), f('VERB', 'impr', 'plur', 'excl')]
    return {'aspetto': 'pf' if perf else 'impf', 'presfut': presfut, 'past': past, 'imp': imp, 'acc': inf}

def forme(inf, R):
    F = forme_grezze(inf, R)
    if not F: return None
    for k, v in CORREZIONI.get(inf, {}).items(): F[k] = v if k == 'aspetto' else v.split()
    # qualche cella ha maiuscole o una «a» latina accentata
    for k in ('presfut', 'past', 'imp'):
        F[k] = [f.lower().replace('á', 'а').replace('-', '') for f in F[k]]
    return F

def forme_grezze(inf, R):
    r = R.get(yo(inf))
    if r and r['past_m'] and r['presfut_sg3'] and r['aspect']:
        asp = {'perfective': 'pf', 'imperfective': 'impf'}.get(r['aspect'], 'due')
        return {'aspetto': asp,
                'presfut': [pulisci(r['presfut_' + k]) for k in ('sg1','sg2','sg3','pl1','pl2','pl3')],
                'past': [pulisci(r['past_' + k]) for k in ('m','f','n','pl')],
                'imp': [pulisci(r['imperative_sg']), pulisci(r['imperative_pl'])],
                'acc': pulisci(r['accented']) and re.split(r'[,;]', r['accented'])[0].strip()}
    return forme_pymorphy(inf)

def coniugazioni(inf, F):
    pf = F['aspetto'] == 'pf'
    pieno = lambda a: a if all(a) else None
    out = {}
    if inf in IMPERSONALI:
        if not pf: out['pres'] = pieno([F['presfut'][2]])
        out['past'] = pieno([F['past'][2]])
        out['fut'] = pieno([F['presfut'][2] if pf else 'будет ' + inf])
    else:
        if not pf: out['pres'] = pieno(F['presfut'])
        out['past'] = pieno(F['past'])
        if inf not in SENZA_IMPERATIVO: out['imp'] = pieno(F['imp'])
        out['fut'] = pieno(F['presfut'] if pf else [a + ' ' + inf for a in AUSILIARE])
    return {k: v for k, v in out.items() if v}

def controlla(inf, con):
    """Ogni forma, riletta da pymorphy3, deve tornare allo stesso verbo."""
    dubbi = []
    for tempo, lista in con.items():
        for f in lista:
            w = f.split()[-1] if f.startswith('буд') else f
            if not any(yo(p.normal_form) == yo(inf) for p in M.parse(w)): dubbi.append(f'{tempo}:{f}')
    return dubbi

def testi(o):
    if isinstance(o, str): yield o
    elif isinstance(o, dict):
        for v in o.values(): yield from testi(v)
    elif isinstance(o, list):
        for v in o: yield from testi(v)

def main():
    d = os.environ.get('OPENRUSSIAN_DIR')
    if not d or not os.path.exists(os.path.join(d, 'verbs.csv')): sys.exit('serve OPENRUSSIAN_DIR con verbs.csv')
    R = {}
    with open(os.path.join(d, 'verbs.csv'), encoding='utf-8') as fh:
        for r in csv.DictReader(fh, delimiter='\t'): R.setdefault(yo(r['bare']), r)
    percorso = os.path.join(RADICE, 'knowledge.json')
    K = json.load(open(percorso, encoding='utf-8'))
    C = json.load(open(os.path.join(RADICE, 'corso.json'), encoding='utf-8'))
    ho = {yo(nudo(v['inf'])) for v in K['verbi']}

    nuovi = []   # (infinito, traduzione, giorno del corso o None, translit del corso)
    for g in C['giorni']:
        for p in g.get('parole', []):
            if p['t'] != 'v': continue
            w = nudo(p['ru'])
            riflesso = w.endswith(' себя')
            inf = INFINITO.get(w, w)
            if yo(inf) in ho: continue
            ho.add(yo(inf))
            nuovi.append((inf, p['it'], g['g'], None if inf != w else p.get('tr'), riflesso))
    for riga in EXTRA.split('\n'):
        if not riga.strip(): continue
        inf, it = riga.split('=', 1)
        if yo(inf) in ho: continue
        ho.add(yo(inf))
        nuovi.append((inf, it, None, None, False))

    n = max(int(v['id'][4:]) for v in K['verbi'])
    saltati, dubbi = [], []
    for inf, it, giorno, tr, riflesso in nuovi:
        base = inf[:-len(' себя')] if riflesso else inf
        F = forme(base, R)
        con = coniugazioni(base, F) if F else {}
        if 'past' not in con or 'fut' not in con: saltati.append(inf); continue
        x = controlla(base, con)
        if x: dubbi.append((inf, x))
        if riflesso: con = {k: [f + ' себя' for f in v] for k, v in con.items()}
        tu = F['presfut'][1]
        gruppo = 'irr' if IRREGOLARI.search(base) else ('2' if re.search(r'ишь(ся)?$', tu) or base in IMPERSONALI and re.search(r'ит(ся)?$', F['presfut'][2]) else '1')
        if F['aspetto'] == 'pf' and 'impersonale' not in it: it += ' (perfettivo)'
        n += 1
        v = {'id': f'verb{n:03d}', 'inf': inf, 'translit_inf': tr or translit(F['acc']), 'en': it,
             'gruppo': gruppo, 'categoria': CAT.get(base, 'azioni'), 'coniugazioni': con}
        if base in IMPERSONALI: v['impersonale'] = True
        if giorno: v['giorno'] = giorno      # entra nei giri a sorpresa da quel giorno
        else: v['extra'] = True              # si consulta, ma non esce a sorpresa
        K['verbi'].append(v)

    aggiunti = len(nuovi) - len(saltati)
    if aggiunti:
        K['meta']['versione'] += 1
        K['meta']['aggiornato'] = '2026-12-30'
        with open(percorso, 'w', encoding='utf-8') as fh:
            json.dump(K, fh, ensure_ascii=False, indent=2)
    print(f'aggiunti {aggiunti}, totale {len(K["verbi"])}')
    if saltati: print('SALTATI:', saltati)
    for i, x in dubbi: print('da guardare:', i, x[:8])

if __name__ == '__main__': main()
