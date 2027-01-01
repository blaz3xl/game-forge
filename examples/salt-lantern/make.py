#!/usr/bin/env python3
"""
A small made-up game, Salt Lantern, to see both pages of game-forge without painting anything or asking anybody:

  python3 examples/salt-lantern/make.py [folder] [--lang en|es] [--until idea|trial]

Everything in it is invented and made by these few scripts. Its "design sheets" were not painted: they are drawn by the forge from its own
models, because an example has to work without an account. In a real game the sheets come first and the models are made from them.
"""
import argparse
import json
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
SKILL = HERE.parents[1] / 'skills' / 'game-forge'
sys.path[:0] = [str(SKILL / 'scripts'), str(HERE)]

from PIL import Image

import keeper
import lampsnap
import lantern
import light
from forge import look, painters, plan

GROUND = (200, 200, 200)
TEXT = {
    'en': {
        'look': 'A picture book of the sea: big round shapes, thick cloth and old brass, worn by salt. Warm lamps against a cold coast.',
        'line': 'no drawn outline; the silhouette is read by its shape and its colour', 'light': 'late light from the left, warm, with violet shadows; whatever is a lamp lights by itself',
        'proportions': 'five heads tall, large hands and boots, short legs', 'materials': 'oilskin with a soft shine, rough wool, dull brass, wet stone',
        'never': ['realistic skin or cloth', 'shiny toy plastic', 'black outlines', 'neon colours'], 'palette': ['oilskin', 'sea', 'sail', 'rust', 'brass', 'pine'],
        'names': {'keeper': ('The keeper', 'You. Sixty years lighting the same lamp, and tonight it went out.'), 'lampsnap': ('Lampsnap', 'Crabs that live in lost ship\'s lamps. They snap at whoever wants the light back.'),
                  'lantern': ('The salt lantern', 'The only light you carry. It is always in the hand, so it is always seen.'), 'light': ('The Light', 'Home: the rock, the house, the tower and the pier. Every night begins and ends here.'),
                  'pilot': ('The pilot', 'Brings the boat on Mondays, and the news.'), 'netmender': ('The net mender', 'Sells rope, oil and advice.'), 'gullking': ('The gull king', 'Steals what shines. The first of the two great ones.'), 'moth': ('Lamp moths', 'They come in clouds and drink the flame.'),
                  'boathook': ('The boathook', 'Pushes, pulls and, if it must, hits.'), 'oilcan': ('The oil can', 'What keeps the night out, by the drop.'), 'pier': ('The long pier', 'Shops, nets and somebody to talk to.'), 'cave': ('The tide cave', 'Opens twice a day.'), 'flare': ('Flare', 'The lantern burns white for a moment, and everything that hates light runs.')},
        'bank': 'Both skeletons come with the plugin, ready-made, with fingers and with the movements of the trial; the rest of the movements are taken from the same bank',
        'idea': ['The moths are a cloud: I have not tried yet how many a phone can move.', 'The gull king flies, and the flying bones of the bank have only ten movements.'],
        'trial_words': 'The keeper and a Lampsnap, as they will be in the game.', 'clips': {'Idle_Lantern': 'With the lantern', 'Walk': 'Walk', 'Run': 'Run', 'Greet': 'Greet', 'Idle': 'At rest', 'Warn': 'Warning', 'Attack': 'Snap', 'Hit': 'Hurt'},
        'pieces': {'keeper': 'His coat is one stiff piece over soft trousers, so the hem holds its shape when he walks. The lantern hangs from the hand that carries it.', 'lampsnap': 'The front legs of the bank became claws, one larger than the other. The lamp sits on its back and lights by itself.'},
        'trial': ['When he runs, a knee shows through the hem of the coat: the coat needs a bone of its own in front.', 'The lantern hangs straight down: in the game it will also swing.'],
    },
    'es': {
        'look': 'Un cuento ilustrado del mar: formas grandes y redondas, tela gruesa y latón viejo, gastados por la sal. Lámparas cálidas contra una costa fría.',
        'line': 'sin contorno dibujado; la silueta se lee por la forma y el color', 'light': 'luz tardía desde la izquierda, cálida, con sombras violetas; lo que es una lámpara da luz por sí mismo',
        'proportions': 'cinco cabezas de alto, manos y botas grandes, piernas cortas', 'materials': 'hule con un brillo suave, lana áspera, latón apagado, piedra mojada',
        'never': ['piel o tela realistas', 'plástico brillante de juguete', 'contornos negros', 'colores de neón'], 'palette': ['hule', 'mar', 'vela', 'óxido', 'latón', 'pino'],
        'names': {'keeper': ('El farero', 'Eres tú. Sesenta años encendiendo la misma lámpara, y esta noche se ha apagado.'), 'lampsnap': ('Pinzalámparas', 'Cangrejos que viven en faroles de barcos perdidos. Atacan a quien quiere recuperar la luz.'),
                  'lantern': ('El farol de sal', 'La única luz que llevas. Siempre va en la mano, así que siempre se ve.'), 'light': ('El Faro', 'Tu casa: la roca, la vivienda, la torre y el embarcadero. Cada noche empieza y acaba aquí.'),
                  'pilot': ('La capitana', 'Trae el barco los lunes, y las noticias.'), 'netmender': ('El remendador de redes', 'Vende cuerda, aceite y consejos.'), 'gullking': ('El rey gaviota', 'Roba lo que brilla. El primero de los dos grandes.'), 'moth': ('Polillas de lámpara', 'Vienen en nube y se beben la llama.'),
                  'boathook': ('El bichero', 'Empuja, tira y, si hace falta, pega.'), 'oilcan': ('La aceitera', 'Lo que mantiene fuera la noche, gota a gota.'), 'pier': ('El muelle largo', 'Tiendas, redes y alguien con quien hablar.'), 'cave': ('La cueva de la marea', 'Se abre dos veces al día.'), 'flare': ('Destello', 'El farol arde blanco un momento, y huye todo lo que odia la luz.')},
        'bank': 'Los dos esqueletos vienen con el plugin, ya hechos, con dedos y con los movimientos de la prueba; los demás movimientos salen del mismo banco',
        'idea': ['Las polillas son una nube: aún no he probado cuántas puede mover un móvil.', 'El rey gaviota vuela, y los huesos voladores del banco solo traen diez movimientos.'],
        'trial_words': 'El farero y un Pinzalámparas, tal como estarán en el juego.', 'clips': {'Idle_Lantern': 'Con el farol', 'Walk': 'Andar', 'Run': 'Correr', 'Greet': 'Saludar', 'Idle': 'En reposo', 'Warn': 'Amenaza', 'Attack': 'Pinzazo', 'Hit': 'Herido'},
        'pieces': {'keeper': 'El abrigo es una pieza rígida sobre pantalones blandos, así que el bajo no pierde la forma cuando anda. El farol cuelga de la mano que lo lleva.', 'lampsnap': 'Las patas delanteras del banco son ahora pinzas, una más grande que la otra. El farol va en la espalda y da luz por sí mismo.'},
        'trial': ['Cuando corre, una rodilla asoma por el bajo del abrigo: al abrigo le falta un hueso propio delante.', 'El farol cuelga a plomo: en el juego además se balanceará.'],
    },
}
THINGS = [('keeper', 'person', 'hero', True), ('pilot', 'person', 'cast', False), ('netmender', 'person', 'cast', False), ('lampsnap', 'creature', 'crowd', True), ('moth', 'creature', 'crowd', False), ('gullking', 'creature', 'hero', False),
          ('lantern', 'object', 'hero', True), ('boathook', 'object', 'cast', False), ('oilcan', 'object', 'cast', False), ('light', 'place', 'hero', True), ('pier', 'place', 'cast', False), ('cave', 'place', 'cast', False), ('flare', 'skill', 'cast', False)]


def sheet(parts, views, px, gap=70):
    """The views side by side on the flat grey of a design sheet, all at one scale."""
    s = look.of(parts)
    all_ = [look.bounds(s, a, b) for a, b in views]
    lo, hi = min(b[1] for b in all_), max(b[3] for b in all_)
    m = (hi - lo) * .05
    ims = [look.draw(s, a, b, px, (x[0] - m, lo - m, x[2] + m, hi + m), back=GROUND) for (a, b), x in zip(views, all_)]
    out = Image.new('RGB', (sum(i.width for i in ims) + gap * (len(ims) - 1), px), GROUND)
    x = 0
    for i in ims: out.paste(i, (x, 0)); x += i.width + gap
    return out


def write(path, what): path.parent.mkdir(parents=True, exist_ok=True); path.write_text(json.dumps(what, ensure_ascii=False, indent=1) + '\n', encoding='utf-8')


def make(folder, lang='en', until='trial'):
    at, t, bank = Path(folder) / 'forge', TEXT[lang], SKILL / 'assets' / 'bank'
    for id_ in ('keeper', 'lampsnap', 'lantern', 'light'): (at / 'things' / id_ / 'sheets').mkdir(parents=True, exist_ok=True); (at / 'things' / id_ / 'out').mkdir(exist_ok=True)
    write(at / 'style.json', {
        'game': 'Salt Lantern', 'language': lang, 'genre': 'adventure', 'family': 'toon', **{k: t[k] for k in ('look', 'line', 'light', 'proportions', 'materials')},
        'palette': dict(zip(t['palette'], ('#e0a22e', '#2f5560', '#efe3c8', '#b8512f', '#a87c34', '#37513a'))), 'accent': '#b8512f', 'never': t['never'], 'ground': 'light grey (#c8c8c8)',
        'camera': 'from above at 32 degrees, a person about 170 pixels high', 'person_pixels': 170, 'camera_pitch': 32, 'person': 1.66, 'engine': 'three.js, in the browser, computer and phone', 'axes': 'metres, y up, the front looks along +z',
        'budget': {'person': 12000, 'creature': 9000, 'weapon': 3000, 'bones_per_corner': 4, 'picture': 1024, 'kilobytes': 1500}, 'rules': {'warning': .45, 'free_only': True, 'helpers': 0}, 'sound': {'world': '', 'hits': '', 'magic': '', 'music': ''}, 'sources': [], 'assumed': []})
    write(at / 'plan.json', {'bank': {'file': 'bank.glb', 'from': 'Mesh2Motion', 'licence': 'CC0', 'url': 'https://github.com/Mesh2Motion/mesh2motion-app', 'why': t['bank']},
                             'things': [{'id': i, 'kind': k, 'name': t['names'][i][0], 'why': t['names'][i][1], 'level': l, **({'sample': True} if s else {})} for i, k, l, s in THINGS], 'clips': {}, 'skills': []})
    write(at / 'pages' / 'idea.json', {'doubts': t['idea']})
    out = lambda i: at / 'things' / i / 'out' / f'{i}.glb'
    man, _ = keeper.build(bank / 'starter-human.glb', out('keeper'), ['Idle_Lantern', 'Walk', 'Run', 'Greet'])
    crab, _ = lampsnap.build(bank / 'starter-manylegs.glb', out('lampsnap'), ['Idle', 'Walk', 'Warn', 'Attack', 'Hit'])
    lamp = lantern.build(out('lantern'))
    sheet(man, [(0, 0), (35, 0), (90, 0), (180, 0)], 760).save(at / 'things' / 'keeper' / 'sheets' / 'turnaround.png')
    sheet(crab, [(30, 16), (180, 16)], 620).save(at / 'things' / 'lampsnap' / 'sheets' / 'creature.png')
    sheet(lamp, [(0, 0), (35, 12), (90, 0)], 620, 110).save(at / 'things' / 'lantern' / 'sheets' / 'object.png')
    light.sheet(at / 'things' / 'light' / 'sheets' / 'place.png')
    hold = {'hand': 'hand_r', 'palm': [0, .09, .03], 'turn': [0, 0, 0], 'grip': [0, 0, 0], 'hang': True}
    write(at / 'things' / 'lantern' / 'hold.json', hold)
    clips = lambda *names: [{'name': n, 'label': t['clips'][n]} for n in names]
    write(at / 'pages' / 'trial.json', {'words': t['trial_words'], 'pieces': [
        {'thing': 'keeper', 'file': 'things/keeper/out/keeper.glb', 'clips': clips('Idle_Lantern', 'Walk', 'Run', 'Greet'), 'looks': [{'of': 'face', 'clip': 'Idle_Lantern', 'at': .6}, {'of': 'gesture', 'clip': 'Greet', 'at': 1.5}], 'words': t['pieces']['keeper'], 'with': [{'file': 'things/lantern/out/lantern.glb', 'hold': 'things/lantern/hold.json'}]},
        {'thing': 'lampsnap', 'file': 'things/lampsnap/out/lampsnap.glb', 'clips': clips('Idle', 'Walk', 'Warn', 'Attack', 'Hit'), 'looks': [{'of': 'face', 'clip': 'Idle', 'at': .6}, {'of': 'gesture', 'clip': 'Warn'}], 'words': t['pieces']['lampsnap']}], 'doubts': t['trial']})
    f = plan.Forge(at)
    if not painters.agreed(f): painters.agree(f, 'hand')
    if until == 'trial' and not f.approved('idea'): f.answer('idea', 'yes', '', 'chat')
    return at


if __name__ == '__main__':
    p = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    p.add_argument('folder', nargs='?', default='salt-lantern-demo'); p.add_argument('--lang', default='en', choices=list(TEXT)); p.add_argument('--until', default='trial', choices=('idea', 'trial'))
    a = p.parse_args()
    at = make(a.folder, a.lang, a.until)
    print(f'{at}\nnow: python3 "{SKILL / "scripts" / "forge.py"}" show {a.until} --open --forge "{at}"')
