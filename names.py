"""Keeps names of games, movies, people and brands out of the translation."""
import re

# languages where a capital letter in mid-sentence means a name (German capitalizes every noun)
CAPITALIZED = {"en", "es", "pt", "fr", "it", "nl", "sv", "pl", "tr", "id"}
CONNECTORS = {"en": {"of", "&"}, "": {"of", "de", "del", "da", "do", "&"}}
ARTICLES = {"the", "la", "los", "las"}  # only after a connector: "Lord of the Rings"
FAMOUS = ["God of War"]  # names made only of everyday words
# capitalized words that do have a translation
TRANSLATABLE = set("""
i i'm i'll i've i'd monday tuesday wednesday thursday friday saturday sunday january february march april may june july
august september october november december christmas easter halloween thanksgiving ramadan
english spanish portuguese french german italian japanese korean chinese russian arabic arab hindi turkish polish dutch
ukrainian swedish indonesian vietnamese thai american british brazilian mexican canadian european african asian latin
australian indian greek roman irish scottish egyptian israeli iranian argentinian colombian chilean norwegian danish
finnish swiss austrian belgian czech hungarian romanian cuban jewish christian catholic muslim islamic buddhist
america americas brazil spain france germany italy japan korea china russia england britain scotland ireland wales mexico
canada europe africa asia australia india turkey poland netherlands holland ukraine sweden indonesia vietnam thailand
egypt israel iran iraq greece switzerland austria belgium portugal norway denmark finland hungary romania morocco
argentina colombia chile peru venezuela cuba philippines london paris rome moscow lisbon geneva
united states kingdom emirates nations union north south east west new york zealand saudi arabia middle eastern western
white house world cup war city street avenue university school earth sun moon mars god lord jesus christ bible church heaven hell
mr mrs ms dr sir madam king queen prince princess president minister senator doctor professor captain general officer
mom mum dad mommy daddy mother father grandma grandpa uncle aunt
internet ok okay tv ai us usa uk eu un dna pc who ceo ufo hiv
estados unidos reino unido corea del sur norte nueva coreia sul nova états-unis royaume-uni stati uniti regno unito
""".split())
# words that only have a capital because they open the sentence
OPENERS = set("""
the a an this that these those there here it its he she they we you his her their our my your what when where who why how
which and but or so if in on at by for from with without to of as is are was were be do does did have has had can could
will would should may might must let let's then now today tomorrow yesterday tonight first second next last after before
while because since until although though however maybe perhaps well oh hey hi hello yes no not just only even also
still all both every each some many most more one two three welcome thanks thank please okay ok right look see watch
el la los las un una este esta ese esa y o pero si en con por para de que cuando como yo tú él ella nosotros hoy
o a os as um uma e mas se em no na com eu você ele ela nós hoje le les une des et mais il elle je nous dans pour
il lo gli i una e ma se io noi oggi
""".split())
_WORD = re.compile(r"[^\W_][\w'’&-]*|&")


def _base(word):
    return re.sub(r"['’]s$", "", word).replace("’", "'").lower()


def find(text, lang, terms=""):
    """Names found in the text, plus the terms the user listed."""
    found = [t for t in (x.strip() for x in re.split(r"[,;\n]", terms)) if t and re.search(rf"(?<!\w){re.escape(t)}(?!\w)", text)]
    if lang in CAPITALIZED:
        found += [t for t in FAMOUS if t in text]
        for sentence in re.finditer(r"[^.!?…]+", text):
            found += _in_sentence(sentence.group(), lang)
    return sorted(set(found), key=len, reverse=True)


def _in_sentence(s, lang):
    words = list(_WORD.finditer(s))

    connectors = CONNECTORS.get(lang, CONNECTORS[""])

    def upper(i):
        w = words[i].group()
        return w[0].isupper() and _base(w) not in ("i", "i'm", "i'll", "i've", "i'd")

    def known(i):
        return _base(words[i].group()) in TRANSLATABLE

    def touching(i):  # only spaces between word i and the next
        return not s[words[i].end():words[i + 1].start()].strip()

    caps = sum(w.group()[0].isupper() for w in words)
    if len(words) >= 4 and caps > 0.7 * len(words):
        return []  # everything is capitalized: capitals mean nothing here
    names, i = [], 0
    while i < len(words):
        if not upper(i) or i == 0 and _base(words[0].group()) in OPENERS:
            i += 1
            continue
        end, parts = i, [i]
        while end + 1 < len(words) and touching(end):
            k = end + 1
            joined = words[k].group() in connectors
            if joined:
                k += 1
                if k < len(words) and words[k].group() in ARTICLES:
                    k += 1
                if k >= len(words) or not all(touching(x) for x in range(end + 1, k)) or not upper(k):
                    break
            elif not (upper(k) and not known(k) and not known(end) or words[k].group().isdigit() and not known(end)):
                break
            end = k
            parts.append(k)
        # everyday words alone are no name; nor is a lone capital that opens the sentence;
        # and outside English a single word is too uncertain
        if not all(known(x) for x in parts) and (len(parts) >= 2 or lang == "en" and i > 0):
            names.append(re.sub(r"['’]s$", "", s[words[i].start():words[end].end()]))
        i = end + 1
    return names


def translate_keeping(text, names, translate):
    """Translates and makes sure the names come out untouched."""
    plain = translate(text)
    if not names or all(n in plain for n in names):
        return plain
    # the translator changed some name: hide the names behind markers it leaves alone
    marked, markers = text, {}
    for n in names:
        m = f"X{len(markers) + 1}"
        if re.search(rf"\b{m}\b", text):
            return plain
        new = re.sub(rf"(?<!\w){re.escape(n)}(?!\w)", m, marked)
        if new != marked:
            marked, markers[m] = new, n
    out = translate(marked)
    count = lambda m, s: len(re.findall(rf"\b{m}\b", s))
    if any(count(m, out) != count(m, marked) for m in markers):
        return plain
    for m, n in markers.items():
        out = re.sub(rf"\b{m}\b", lambda _: n, out)
    return out


def same(a, b):
    """True when the translation adds nothing (only names, for instance)."""
    clean = lambda s: re.sub(r"[\W_]+", "", s).lower()
    return clean(a) == clean(b)
