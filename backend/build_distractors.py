"""
Build pre-generated distractors for all vocabulary words.

Near-miss (slot 1): genuinely confusable word — same semantic field
Medium (slot 2): related but clearly different
Far (slot 3): automatically rotated from a pool of ~200 common words

Usage: python build_distractors.py
"""

import json
import sqlite3
from pathlib import Path

DB_PATH = Path(__file__).parent.parent / "data" / "huginn.db"
OUT_PATH = Path(__file__).parent.parent / "data" / "distractors_generated.json"

# POS-specific far pools — prevents students from eliminating by word type
FAR_POOL_NOUN = [
    # furniture / objects
    "table", "chair", "desk", "lamp", "bottle", "cup", "mug", "plate", "bowl",
    "spoon", "clock", "mirror", "window", "key", "bag", "box", "candle",
    "towel", "blanket", "pillow", "basket", "camera", "screen", "shelf",
    "rug", "stove", "sink", "toilet", "pipe", "tape", "ring", "sofa",
    "mattress", "button", "rope", "wire", "fence", "bench", "curtain",
    "locker", "coin", "map", "toy", "doll", "futon", "umbrella", "mask",
    # body
    "arm", "leg", "nose", "ear", "eye", "finger", "bone", "heart", "brain",
    "stomach", "blood", "skin", "hair", "mouth", "hand", "foot", "shoulder",
    # animals
    "dog", "cat", "bird", "pig", "rat", "wolf", "turtle",
    # transport
    "car", "bus", "boat", "bicycle", "train", "van", "truck", "taxi",
    "wheel", "tire",
    # nature
    "tree", "flower", "cloud", "rain", "sun", "moon", "star", "ice",
    "sand", "smoke", "sky", "field", "seed",
    # food/drink
    "egg", "milk", "bread", "cheese", "coffee", "tea", "meat", "beer",
    "water", "lunch", "dinner",
    # clothing
    "hat", "cap", "shirt", "coat", "dress", "glove", "scarf",
    # places
    "mountain", "ocean", "river", "beach", "forest", "garden", "park",
    "street", "road", "school", "hospital", "house", "office", "kitchen",
    "city", "town", "library", "floor", "roof", "bridge", "tunnel",
    "tower", "elevator", "gate", "pool", "pond", "bath",
    # misc
    "book", "pen", "phone", "ball", "badge", "cable", "cane", "cord",
    "statue", "newspaper", "door",
]

FAR_POOL_VERB = [
    # movement
    "walk", "run", "jump", "climb", "crawl", "swim", "sit", "stand",
    "fall", "push", "pull", "kick", "bend", "turn", "shake", "wave",
    "stretch", "lean", "bounce", "drag", "toss", "flip", "squeeze",
    # communication
    "talk", "speak", "tell", "ask", "say", "shout", "whisper", "yell",
    "sing", "call", "reply", "mention", "scream", "mumble", "mutter",
    # perception / cognition
    "see", "watch", "hear", "listen", "think", "know", "believe",
    "notice", "imagine", "wonder", "guess", "learn", "remember",
    "understand", "realize", "feel", "recognize", "read",
    # everyday actions
    "eat", "drink", "sleep", "wash", "cook", "clean", "cut", "open",
    "close", "break", "build", "fix", "carry", "hold", "drop", "pick",
    "drive", "ride", "fly", "buy", "sell", "pay", "send", "bring",
    "take", "give", "share", "save", "spend", "use", "try", "work",
    "play", "win", "lose", "start", "stop", "wait", "hurry",
    # social / emotional
    "help", "smile", "laugh", "cry", "hug", "kiss", "trust", "care",
    "pray", "thank", "visit", "meet", "join", "invite", "follow",
]

FAR_POOL_ADJ = [
    # size / shape
    "big", "small", "tall", "short", "wide", "thin", "thick", "flat",
    "tiny", "huge", "narrow", "square",
    # quality / state
    "good", "bad", "nice", "great", "fine", "poor", "simple", "easy",
    "hard", "strong", "weak", "rough", "smooth", "sharp", "heavy",
    # appearance
    "pretty", "beautiful", "cute", "clean", "dirty", "dark", "bright",
    "empty", "wet", "dry", "fresh", "rotten",
    # color
    "red", "blue", "green", "yellow", "white", "black", "brown", "orange",
    # temperature / weather
    "hot", "cold", "warm", "cool", "frozen", "snowy",
    # personality / emotion
    "happy", "sad", "angry", "calm", "kind", "mean", "tough", "shy",
    "proud", "smart", "silly", "crazy", "quiet", "loud", "gentle",
    "polite", "rude", "honest", "lazy", "weird", "strange", "funny",
    # time / amount
    "old", "new", "young", "fast", "slow", "early", "late",
    "long", "rich", "safe", "wild", "real", "true", "sure",
]

# Unified fallback pool (for adverbs, prepositions, etc.)
FAR_POOL = FAR_POOL_NOUN + FAR_POOL_ADJ[:15]

# ── Near-miss and medium pairs ──────────────────────────────────────────
# Format: "word": ("near_miss", "medium")
# Near-miss: what a Mongolian beginner would genuinely confuse this with
# Medium: related domain but clearly different
# Rules: NO antonyms. Near-miss = same semantic field. Medium = adjacent field.

NEAR_MEDIUM = {
# ── A ──
"abandon": ("leave", "escape"),
"abate": ("decrease", "reduce"),
"ability": ("skill", "talent"),
"able": ("capable", "ready"),
"abnormal": ("unusual", "strange"),
"about": ("around", "toward"),
"absence": ("lack", "loss"),
"absent": ("gone", "missing"),
"absolute": ("complete", "total"),
"absurd": ("ridiculous", "silly"),
"accept": ("receive", "agree"),
"acceptable": ("decent", "proper"),
"accident": ("incident", "crash"),
"accidentally": ("almost", "hardly"),
"accompany": ("follow", "assist"),
"accomplice": ("criminal", "suspect"),
"accomplish": ("finish", "manage"),
"account": ("report", "record"),
"accurate": ("correct", "exact"),
"accusatory": ("suspicious", "judgmental"),
"accuse": ("blame", "charge"),
"act": ("perform", "pretend"),
"action": ("activity", "motion"),
"activity": ("action", "exercise"),
"actual": ("real", "true"),
"add": ("include", "attach"),
"address": ("approach", "confront"),
"adjourned": ("settle", "complete"),
"adjust": ("change", "modify"),
"admiration": ("respect", "gratitude"),
"admission": ("confession", "entrance"),
"admit": ("reveal", "accept"),
"adult": ("parent", "senior"),
"advance": ("progress", "approach"),
"advice": ("suggestion", "guide"),
"advisory": ("informative", "serious"),
"affair": ("matter", "business"),
"affect": ("influence", "impact"),
"affection": ("devotion", "sympathy"),
"affectionate": ("gentle", "sympathetic"),
"afford": ("pay", "cost"),
"afraid": ("nervous", "worried"),
"after": ("since", "behind"),
"afternoon": ("evening", "morning"),
"again": ("also", "already"),
"against": ("toward", "between"),
"age": ("year", "period"),
"aggressive": ("fierce", "harsh"),
"agitate": ("shake", "stir"),
"ago": ("before", "already"),
"agonized": ("distressed", "desperate"),
"agony": ("pain", "despair"),
"agree": ("approve", "accept"),
"agreement": ("approval", "deal"),
"ahead": ("further", "beyond"),
"air": ("atmosphere", "breath"),
"aircraft": ("helicopter", "ambulance"),
"aisle": ("corridor", "hallway"),
"alarm": ("warning", "signal"),
"alcohol": ("beer", "drug"),
"alcoholic": ("drunk", "ill"),
"alive": ("awake", "conscious"),
"all": ("every", "whole"),
"alley": ("street", "corridor"),
"allow": ("let", "approve"),
"almost": ("quite", "hardly"),
"alone": ("lonely", "single"),
"along": ("around", "toward"),
"already": ("yet", "still"),
"also": ("too", "even"),
"altar": ("temple", "gravestone"),
"although": ("though", "however"),
"always": ("often", "ever"),
"ambulance": ("helicopter", "hospital"),
"america": ("country", "nation"),
"amount": ("count", "total"),
"and": ("also", "plus"),
"anger": ("frustration", "anxiety"),
"angry": ("furious", "annoyed"),
"anguished": ("distressed", "desperate"),
"animal": ("creature", "bird"),
"annoyed": ("frustrated", "irritable"),
"annual": ("daily", "regular"),
"another": ("other", "different"),
"answer": ("reply", "explanation"),
"antenna": ("wire", "cable"),
"anxiety": ("fear", "panic"),
"anxious": ("nervous", "worried"),
"any": ("some", "each"),
"anybody": ("anyone", "someone"),
"anymore": ("still", "yet"),
"anyone": ("anybody", "someone"),
"anything": ("something", "everything"),
"anyway": ("however", "although"),
"anywhere": ("somewhere", "nowhere"),
"apartment": ("room", "house"),
"apologize": ("sorry", "forgive"),
"apology": ("regret", "pardon"),
"appeal": ("request", "plead"),
"appendix": ("organ", "intestine"),
"appointment": ("meeting", "interview"),
"appreciate": ("value", "enjoy"),
"appreciative": ("grateful", "cheerful"),
"apprehended": ("arrest", "capture"),
"apprentice": ("intern", "student"),
"approach": ("advance", "arrive"),
"approval": ("agreement", "permission"),
"approve": ("accept", "agree"),
"april": ("march", "june"),
"apron": ("dress", "coat"),
"are": ("is", "were"),
"area": ("place", "district"),
"argue": ("dispute", "discuss"),
"argument": ("dispute", "fight"),
"arm": ("hand", "shoulder"),
"around": ("about", "toward"),
"arrest": ("capture", "charge"),
"arrive": ("come", "reach"),
"arson": ("fire", "crime"),
"article": ("report", "document"),
"as": ("like", "while"),
"ashamed": ("embarrassed", "guilty"),
"aside": ("away", "behind"),
"ask": ("question", "request"),
"assailant": ("criminal", "stranger"),
"assault": ("violence", "crime"),
"assertive": ("confident", "aggressive"),
"assertiveness": ("confidence", "courage"),
"assess": ("examine", "check"),
"assist": ("help", "support"),
"assistant": ("clerk", "worker"),
"association": ("organization", "community"),
"assumption": ("belief", "guess"),
"assure": ("promise", "convince"),
"at": ("in", "with"),
"ate": ("eat", "chew"),
"atmosphere": ("air", "mood"),
"attach": ("connect", "add"),
"attend": ("join", "visit"),
"attention": ("focus", "interest"),
"attentive": ("aware", "curious"),
"attitude": ("behavior", "mood"),
"audience": ("crowd", "spectator"),
"auditory": ("oral", "physical"),
"august": ("june", "december"),
"authoritative": ("firm", "confident"),
"authority": ("power", "control"),
"available": ("ready", "free"),
"average": ("normal", "common"),
"avoid": ("escape", "prevent"),
"awake": ("alive", "aware"),
"aware": ("awake", "attentive"),
"away": ("gone", "far"),
"awful": ("terrible", "horrible"),
# ── B ──
"baby": ("infant", "child"),
"backpack": ("bag", "briefcase"),
"bad": ("awful", "terrible"),
"badge": ("label", "sign"),
"bag": ("backpack", "box"),
"balance": ("stability", "weight"),
"balding": ("thin", "short"),
"ball": ("toy", "game"),
"band": ("group", "team"),
"bandages": ("cloth", "tape"),
"bar": ("cafe", "restaurant"),
"basic": ("simple", "easy"),
"basket": ("bowl", "box"),
"bath": ("wash", "clean"),
"bathroom": ("restroom", "bedroom"),
"bathtub": ("sink", "bath"),
"battle": ("fight", "war"),
"be": ("is", "exist"),
"beach": ("sea", "ocean"),
"beanie": ("cap", "hat"),
"bear": ("carry", "hold"),
"beard": ("mustache", "hair"),
"beat": ("hit", "strike"),
"beautiful": ("pretty", "cute"),
"became": ("become", "was"),
"because": ("since", "although"),
"become": ("turn", "grow"),
"bed": ("couch", "mattress"),
"bedroom": ("room", "bathroom"),
"beep": ("click", "alarm"),
"beer": ("alcohol", "coffee"),
"before": ("until", "since"),
"beg": ("plead", "pray"),
"began": ("begin", "start"),
"begin": ("start", "commence"),
"beginning": ("start", "opening"),
"begun": ("begin", "start"),
"behavior": ("attitude", "action"),
"behind": ("past", "between"),
"being": ("person", "creature"),
"belief": ("faith", "opinion"),
"believe": ("trust", "think"),
"belong": ("own", "fit"),
"bench": ("chair", "seat"),
"bend": ("curl", "lean"),
"benefit": ("help", "favor"),
"best": ("excellent", "great"),
"bet": ("gamble", "guess"),
"betray": ("lie", "abandon"),
"between": ("within", "around"),
"beyond": ("further", "past"),
"bicycle": ("car", "bus"),
"big": ("huge", "large"),
"bird": ("cat", "dog"),
"birth": ("delivery", "pregnancy"),
"bit": ("piece", "part"),
"biting": ("chew", "eat"),
"black": ("dark", "brown"),
"blackboard": ("whiteboard", "screen"),
"blade": ("cleaver", "sharp"),
"blame": ("accuse", "charge"),
"blanket": ("pillow", "towel"),
"bleeding": ("blood", "wound"),
"blind": ("hidden", "dark"),
"blockage": ("clog", "stuck"),
"blood": ("bleeding", "wound"),
"bloody": ("bleeding", "red"),
"blouse": ("shirt", "dress"),
"blow": ("push", "throw"),
"blue": ("green", "brown"),
"blush": ("flushed", "embarrassed"),
"board": ("enter", "climb"),
"boardwalk": ("sidewalk", "bridge"),
"boat": ("vessel", "car"),
"body": ("flesh", "person"),
"boiling": ("hot", "cook"),
"bone": ("teeth", "skin"),
"bonk": ("hit", "smack"),
"book": ("magazine", "document"),
"born": ("birth", "beginning"),
"boss": ("supervisor", "director"),
"both": ("each", "all"),
"bother": ("hassle", "trouble"),
"bottle": ("cup", "glass"),
"bottom": ("floor", "ground"),
"bought": ("got", "pay"),
"bounce": ("jump", "drop"),
"bow": ("bend", "kneel"),
"bowl": ("cup", "plate"),
"box": ("bag", "basket"),
"boy": ("kid", "child"),
"boyfriend": ("partner", "husband"),
"brain": ("mind", "heart"),
"brainwash": ("convince", "control"),
"branch": ("stick", "tree"),
"brat": ("kid", "fool"),
"bread": ("cheese", "meat"),
"break": ("split", "crash"),
"breakfast": ("lunch", "dinner"),
"breast": ("chest", "body"),
"breath": ("air", "lung"),
"breathe": ("gasp", "pant"),
"breathing": ("gasp", "pant"),
"bridge": ("road", "tunnel"),
"briefcase": ("bag", "folder"),
"bring": ("carry", "deliver"),
"broke": ("poor", "empty"),
"broken": ("split", "weak"),
"brother": ("father", "son"),
"brought": ("took", "sent"),
"brown": ("black", "orange"),
"brows": ("eyebrow", "face"),
"bubble": ("ball", "drop"),
"build": ("create", "develop"),
"building": ("house", "tower"),
"bun": ("bread", "hair"),
"burden": ("weight", "trouble"),
"bus": ("car", "taxi"),
"bushes": ("tree", "plant"),
"business": ("company", "work"),
"businessman": ("worker", "boss"),
"but": ("however", "although"),
"button": ("key", "switch"),
"buy": ("pay", "afford"),
"bye": ("farewell", "hello"),
# ── C ──
"cabinets": ("shelf", "locker"),
"cable": ("wire", "cord"),
"cafe": ("restaurant", "bar"),
"cafeteria": ("restaurant", "kitchen"),
"call": ("phone", "shout"),
"calm": ("quiet", "gentle"),
"came": ("arrive", "go"),
"camera": ("phone", "screen"),
"campus": ("school", "building"),
"can": ("could", "may"),
"cancer": ("disease", "illness"),
"candidate": ("applicant", "student"),
"candle": ("lamp", "light"),
"cane": ("stick", "rope"),
"cap": ("hat", "beanie"),
"capable": ("able", "skilled"),
"capture": ("catch", "arrest"),
"car": ("bus", "truck"),
"cardiac": ("medical", "physical"),
"cardigan": ("sweater", "jacket"),
"care": ("concern", "attention"),
"carry": ("hold", "bring"),
"case": ("situation", "incident"),
"casualties": ("victim", "death"),
"cat": ("dog", "bird"),
"catch": ("grab", "hold"),
"ceiling": ("roof", "floor"),
"celebrate": ("enjoy", "party"),
"cemetery": ("gravestone", "funeral"),
"certain": ("sure", "confident"),
"chair": ("bench", "seat"),
"chance": ("opportunity", "risk"),
"change": ("adjust", "shift"),
"chaos": ("mess", "crisis"),
"chaotic": ("messy", "crazy"),
"character": ("person", "personality"),
"charge": ("cost", "accuse"),
"chart": ("map", "document"),
"chase": ("follow", "run"),
"check": ("examine", "test"),
"checkered": ("striped", "decorated"),
"cheek": ("face", "jaw"),
"cheerful": ("happy", "joyful"),
"cheese": ("bread", "meat"),
"chest": ("breast", "stomach"),
"chew": ("bite", "eat"),
"chief": ("boss", "leader"),
"child": ("kid", "infant"),
"children": ("kid", "family"),
"choice": ("option", "decision"),
"choose": ("pick", "select"),
"chopsticks": ("spoon", "spatula"),
"chose": ("pick", "decide"),
"chosen": ("select", "pick"),
"cigarette": ("smoke", "drug"),
"city": ("town", "country"),
"cityscape": ("landscape", "view"),
"claim": ("state", "demand"),
"clap": ("tap", "slap"),
"clasp": ("grip", "hold"),
"class": ("group", "grade"),
"classroom": ("office", "library"),
"clean": ("wash", "sweep"),
"clear": ("obvious", "plain"),
"cleaver": ("blade", "knife"),
"clench": ("grip", "squeeze"),
"clerk": ("assistant", "worker"),
"click": ("tap", "press"),
"cliff": ("mountain", "edge"),
"climb": ("crawl", "jump"),
"cling": ("grip", "hold"),
"clinic": ("hospital", "office"),
"clinical": ("medical", "professional"),
"clock": ("watch", "time"),
"clog": ("block", "stuck"),
"close": ("shut", "near"),
"closer": ("near", "closer"),
"cloth": ("fabric", "towel"),
"cloud": ("sky", "rain"),
"clutter": ("mess", "stuff"),
"coat": ("jacket", "shirt"),
"coffee": ("tea", "beer"),
"coffin": ("gravestone", "box"),
"coin": ("money", "dollar"),
"cold": ("cool", "frozen"),
"collapse": ("fall", "crash"),
"colleague": ("coworker", "friend"),
"college": ("university", "school"),
"column": ("pillar", "section"),
"come": ("arrive", "reach"),
"comfort": ("relief", "ease"),
"comfortable": ("easy", "calm"),
"commence": ("begin", "start"),
"commit": ("promise", "perform"),
"commitment": ("promise", "duty"),
"common": ("normal", "regular"),
"communicate": ("talk", "speak"),
"communication": ("message", "signal"),
"community": ("neighborhood", "society"),
"company": ("business", "team"),
"compare": ("match", "relate"),
"compensated": ("pay", "reward"),
"compete": ("race", "fight"),
"complain": ("argue", "grumble"),
"complete": ("finish", "total"),
"complex": ("difficult", "complicated"),
"computer": ("laptop", "machine"),
"conceive": ("imagine", "create"),
"concentrate": ("focus", "think"),
"concern": ("worry", "care"),
"conclusion": ("end", "result"),
"condescending": ("rude", "arrogant"),
"condition": ("state", "disease"),
"confession": ("admission", "secret"),
"confidence": ("courage", "pride"),
"confident": ("certain", "proud"),
"confirm": ("verify", "assure"),
"confront": ("face", "address"),
"confuse": ("mistake", "wonder"),
"congratulations": ("greeting", "welcome"),
"conjecture": ("guess", "assumption"),
"connect": ("attach", "link"),
"conscience": ("guilt", "mind"),
"consciousness": ("awareness", "mind"),
"consent": ("permission", "approval"),
"consideration": ("thought", "concern"),
"consultation": ("meeting", "advice"),
"contemplate": ("consider", "think"),
"contemplative": ("thoughtful", "reflective"),
"contemptuous": ("scornful", "rude"),
"content": ("happy", "satisfied"),
"contorted": ("twisted", "bent"),
"contractions": ("pain", "squeeze"),
"contribute": ("help", "share"),
"control": ("manage", "power"),
"convey": ("express", "deliver"),
"convince": ("persuade", "assure"),
"convulsions": ("tremble", "shake"),
"cook": ("chef", "food"),
"coordinate": ("organize", "plan"),
"copy": ("duplicate", "model"),
"cord": ("rope", "wire"),
"corner": ("edge", "side"),
"correct": ("accurate", "proper"),
"corridor": ("hallway", "aisle"),
"cost": ("price", "value"),
"couch": ("sofa", "bed"),
"could": ("can", "might"),
"count": ("number", "amount"),
"country": ("nation", "city"),
"couple": ("pair", "group"),
"courage": ("bravery", "confidence"),
"court": ("trial", "justice"),
"coverage": ("report", "news"),
"crane": ("machine", "bird"),
"crash": ("collapse", "hit"),
"crawl": ("climb", "walk"),
"crazed": ("crazy", "wild"),
"crazy": ("mad", "weird"),
"creak": ("squeal", "click"),
"create": ("build", "develop"),
"creature": ("animal", "being"),
"creepy": ("scary", "weird"),
"crib": ("bed", "cradle"),
"cried": ("cry", "weep"),
"crime": ("murder", "assault"),
"criminal": ("thief", "gangster"),
"crisis": ("emergency", "disaster"),
"critical": ("crucial", "serious"),
"crop": ("harvest", "plant"),
"crosswalk": ("sidewalk", "pavement"),
"crowd": ("group", "audience"),
"crucial": ("critical", "essential"),
"cruel": ("harsh", "mean"),
"cry": ("weep", "sob"),
"cubicle": ("office", "desk"),
"culled": ("eliminate", "remove"),
"cup": ("mug", "glass"),
"curable": ("treatable", "medical"),
"cure": ("heal", "treat"),
"curious": ("eager", "interested"),
"curl": ("bend", "twist"),
"current": ("present", "recent"),
"curse": ("swear", "damn"),
"curtain": ("cloth", "window"),
"customer": ("guest", "visitor"),
"cut": ("slice", "chop"),
"cute": ("pretty", "beautiful"),
"cynical": ("skeptical", "sarcastic"),
# ── D ──
"dad": ("father", "grandpa"),
"daily": ("annual", "regular"),
"dammit": ("damn", "curse"),
"damn": ("curse", "dammit"),
"dance": ("music", "song"),
"danger": ("risk", "threat"),
"dangerous": ("risky", "harmful"),
"dark": ("dim", "grim"),
"darker": ("dim", "grim"),
"darkness": ("shadow", "night"),
"data": ("information", "fact"),
"day": ("morning", "night"),
"dead": ("dying", "gone"),
"deadline": ("limit", "schedule"),
"deal": ("handle", "trade"),
"dear": ("honey", "precious"),
"death": ("dying", "loss"),
"deathbed": ("coffin", "hospital"),
"debris": ("mess", "clutter"),
"december": ("november", "august"),
"decent": ("proper", "acceptable"),
"decide": ("choose", "determine"),
"decision": ("choice", "option"),
"decisive": ("firm", "confident"),
"decorated": ("ornate", "fancy"),
"decrease": ("reduce", "minimize"),
"defeat": ("loss", "failure"),
"defeatist": ("pessimistic", "hopeless"),
"defect": ("flaw", "problem"),
"defective": ("broken", "flawed"),
"defend": ("protect", "guard"),
"defense": ("protection", "safety"),
"defiance": ("rebellion", "resistance"),
"defiant": ("stubborn", "bold"),
"definitely": ("certainly", "surely"),
"dehydrated": ("thirsty", "dry"),
"dejected": ("depressed", "miserable"),
"delay": ("wait", "pause"),
"delicate": ("fragile", "gentle"),
"deliver": ("bring", "send"),
"delivery": ("package", "send"),
"delusion": ("fantasy", "hallucination"),
"demand": ("request", "claim"),
"dentists": ("doctor", "nurse"),
"deny": ("refuse", "reject"),
"department": ("section", "office"),
"depend": ("rely", "trust"),
"dependable": ("trustworthy", "reliable"),
"depressed": ("sad", "miserable"),
"depression": ("sadness", "anxiety"),
"deserve": ("earn", "merit"),
"desire": ("wish", "want"),
"desk": ("table", "chair"),
"despair": ("hopelessness", "agony"),
"desperate": ("hopeless", "panicked"),
"desperation": ("panic", "anxiety"),
"destroy": ("ruin", "damage"),
"destruction": ("damage", "ruin"),
"determine": ("decide", "figure"),
"detest": ("hate", "dislike"),
"develop": ("grow", "create"),
"devotion": ("loyalty", "affection"),
"diagnosis": ("disease", "treatment"),
"diaper": ("cloth", "baby"),
"did": ("does", "was"),
"die": ("kill", "perish"),
"died": ("kill", "gone"),
"difference": ("change", "gap"),
"different": ("similar", "unique"),
"difficult": ("hard", "complex"),
"dim": ("dark", "faint"),
"dinner": ("lunch", "breakfast"),
"direct": ("guide", "lead"),
"direction": ("path", "way"),
"director": ("boss", "supervisor"),
"dirty": ("messy", "stained"),
"disability": ("illness", "weakness"),
"disabled": ("injured", "impaired"),
"disappear": ("vanish", "fade"),
"disbelief": ("doubt", "shock"),
"disbelieving": ("skeptical", "suspicious"),
"discharge": ("release", "removal"),
"disclosure": ("reveal", "confession"),
"discontinuing": ("stop", "end"),
"discreet": ("careful", "secretive"),
"discriminate": ("prejudice", "judge"),
"discrimination": ("prejudice", "injustice"),
"discuss": ("talk", "argue"),
"disease": ("illness", "sickness"),
"disgusted": ("horrified", "appalled"),
"dish": ("plate", "bowl"),
"dismiss": ("ignore", "reject"),
"disorder": ("disease", "condition"),
"disown": ("abandon", "reject"),
"display": ("show", "reveal"),
"dispute": ("argument", "conflict"),
"disregard": ("ignore", "overlook"),
"disrespectful": ("rude", "nasty"),
"distance": ("space", "length"),
"distinguish": ("recognize", "identify"),
"distraught": ("distressed", "overwhelmed"),
"distressed": ("worried", "anxious"),
"district": ("area", "neighborhood"),
"dizzy": ("nauseous", "sick"),
"do": ("make", "act"),
"doctor": ("nurse", "surgeon"),
"doctoral": ("medical", "academic"),
"doctorese": ("jargon", "language"),
"document": ("paper", "file"),
"does": ("did", "is"),
"dog": ("cat", "bird"),
"doing": ("act", "make"),
"doll": ("toy", "baby"),
"dollar": ("money", "coin"),
"donation": ("gift", "offering"),
"done": ("finish", "complete"),
"doomed": ("fatal", "hopeless"),
"door": ("gate", "entrance"),
"doorway": ("entrance", "exit"),
"dose": ("pill", "amount"),
"doubt": ("suspect", "question"),
"downpour": ("rain", "storm"),
"draft": ("plan", "version"),
"drag": ("pull", "tug"),
"draw": ("paint", "sketch"),
"dread": ("fear", "anxiety"),
"dream": ("wish", "fantasy"),
"dress": ("skirt", "blouse"),
"drew": ("draw", "paint"),
"drink": ("swallow", "sip"),
"dripping": ("pour", "flow"),
"drive": ("ride", "travel"),
"driver": ("passenger", "worker"),
"drool": ("saliva", "spit"),
"drop": ("fall", "spill"),
"droplet": ("drop", "bubble"),
"drove": ("drive", "rode"),
"drug": ("medicine", "pill"),
"drunk": ("alcoholic", "dizzy"),
"dry": ("damp", "rough"),
"during": ("while", "throughout"),
"duty": ("job", "responsibility"),
"dying": ("dead", "ill"),
# ── E ──
"each": ("every", "some"),
"eager": ("enthusiastic", "curious"),
"ear": ("eye", "nose"),
"earlier": ("before", "recently"),
"early": ("soon", "recently"),
"ease": ("comfort", "relief"),
"easier": ("simple", "basic"),
"easy": ("simple", "basic"),
"eat": ("chew", "swallow"),
"economic": ("financial", "commercial"),
"edge": ("corner", "tip"),
"edition": ("version", "copy"),
"education": ("school", "knowledge"),
"effective": ("useful", "efficient"),
"efficacy": ("effectiveness", "value"),
"effort": ("attempt", "struggle"),
"egg": ("bread", "meat"),
"ego": ("pride", "self"),
"eight": ("nine", "five"),
"eighty": ("hundred", "twenty"),
"either": ("neither", "both"),
"electricity": ("power", "energy"),
"electrode": ("wire", "sensor"),
"elementary": ("basic", "primary"),
"elevator": ("stairs", "escalator"),
"eliminate": ("remove", "reduce"),
"else": ("other", "also"),
"elsewhere": ("somewhere", "nearby"),
"embankment": ("cliff", "hill"),
"embarrassed": ("ashamed", "guilty"),
"embrace": ("hug", "hold"),
"emergency": ("crisis", "urgent"),
"emotional": ("sensitive", "sentimental"),
"empathetic": ("sympathetic", "caring"),
"employee": ("worker", "staff"),
"employment": ("job", "work"),
"empty": ("vacant", "hollow"),
"encounter": ("meet", "discover"),
"encourage": ("support", "inspire"),
"end": ("finish", "conclusion"),
"endure": ("suffer", "withstand"),
"enemy": ("rival", "stranger"),
"energy": ("power", "strength"),
"engage": ("involve", "participate"),
"english": ("foreign", "national"),
"enjoy": ("like", "appreciate"),
"enough": ("plenty", "sufficient"),
"enraged": ("furious", "angry"),
"enter": ("arrive", "approach"),
"enthusiastic": ("eager", "excited"),
"entrance": ("doorway", "lobby"),
"episode": ("event", "incident"),
"equal": ("same", "match"),
"error": ("mistake", "fault"),
"escape": ("flee", "avoid"),
"especially": ("particularly", "mainly"),
"essential": ("necessary", "crucial"),
"establish": ("create", "build"),
"eternal": ("permanent", "forever"),
"evaluation": ("assessment", "test"),
"even": ("still", "also"),
"evening": ("morning", "night"),
"event": ("incident", "activity"),
"eventually": ("finally", "someday"),
"ever": ("always", "once"),
"every": ("each", "all"),
"everybody": ("everyone", "somebody"),
"everyone": ("everybody", "somebody"),
"everything": ("anything", "something"),
"evidence": ("proof", "clue"),
"evil": ("cruel", "wicked"),
"exact": ("precise", "accurate"),
"exam": ("test", "quiz"),
"examine": ("check", "inspect"),
"example": ("sample", "model"),
"excellent": ("great", "outstanding"),
"exception": ("rule", "standard"),
"exercise": ("activity", "practice"),
"exhausted": ("tired", "weary"),
"exist": ("live", "remain"),
"exit": ("doorway", "entrance"),
"expect": ("hope", "anticipate"),
"expensive": ("costly", "valuable"),
"experience": ("knowledge", "skill"),
"experiment": ("test", "research"),
"experimentation": ("research", "test"),
"explain": ("describe", "clarify"),
"explanation": ("reason", "description"),
"explosion": ("crash", "blast"),
"extent": ("degree", "limit"),
"extract": ("remove", "pull"),
"extreme": ("severe", "intense"),
"extubate": ("remove", "extract"),
"eye": ("ear", "nose"),
"eyebrow": ("brows", "cheek"),
}

# Split remaining letters into the same dict — continued in build_distractors_fg.py etc.
# For now, load from supplementary files if they exist.

import importlib.util
import sys

def _load_supplements():
    """Load NEAR_MEDIUM data from supplement modules."""
    supp_dir = Path(__file__).parent
    for p in sorted(supp_dir.glob("build_distractors_*.py")):
        mod_name = p.stem
        spec = importlib.util.spec_from_file_location(mod_name, p)
        mod = importlib.util.module_from_spec(spec)
        spec.loader.exec_module(mod)
        if hasattr(mod, "NEAR_MEDIUM"):
            NEAR_MEDIUM.update(mod.NEAR_MEDIUM)


# ── Corrections for near/medium values that aren't in vocabulary ──────────
# These override entries from main dict or supplements where the original
# near_miss or medium word doesn't exist in the DB.
FIXES = {
    "absent": ("gone", "left"),
    "adjust": ("change", "fix"),
    "affect": ("influence", "change"),
    "afraid": ("nervous", "anxious"),
    "alive": ("awake", "aware"),
    "anxious": ("nervous", "tense"),
    "awful": ("terrible", "bad"),
    "candidate": ("student", "intern"),
    "capable": ("able", "strong"),
    "checkered": ("pattern", "decorated"),
    "chew": ("munch", "eat"),
    "clap": ("tap", "hit"),
    "closer": ("near", "close"),
    "cloth": ("towel", "blanket"),
    "colleague": ("fellow", "friend"),
    "complain": ("argue", "bother"),
    "complex": ("difficult", "hard"),
    "condescending": ("rude", "mean"),
    "confirm": ("assure", "check"),
    "consciousness": ("mind", "sense"),
    "contemplative": ("reflective", "calm"),
    "contemptuous": ("rude", "cruel"),
    "content": ("happy", "glad"),
    "contorted": ("curl", "broken"),
    "cook": ("food", "meal"),
    "copy": ("print", "model"),
    "courage": ("confidence", "strength"),
    "crib": ("bed", "baby"),
    "curable": ("cure", "medical"),
    "curious": ("eager", "attentive"),
    "curl": ("bend", "lean"),
    "cut": ("slice", "split"),
    "dangerous": ("risky", "severe"),
    "decorated": ("ornate", "pretty"),
    "defeatist": ("depressed", "sad"),
    "defect": ("error", "problem"),
    "defective": ("broken", "bad"),
    "defiance": ("resistance", "fight"),
    "defiant": ("stubborn", "fierce"),
    "delusion": ("dream", "hallucination"),
    "dependable": ("trustworthy", "honest"),
    "deserve": ("earn", "effort"),
    "despair": ("depression", "agony"),
    "desperate": ("distressed", "frail"),
    "destroy": ("damage", "break"),
    "destruction": ("damage", "crash"),
    "detest": ("hate", "anger"),
    "devotion": ("affection", "faith"),
    "die": ("kill", "death"),
    "dim": ("dark", "shadow"),
    "disabled": ("hurt", "ill"),
    "disappear": ("gone", "fading"),
    "discharge": ("release", "send"),
    "discrimination": ("prejudice", "offense"),
    "disgusted": ("horrified", "angry"),
    "distressed": ("upset", "anxious"),
    "doctorese": ("medicine", "doctor"),
    "doomed": ("fatal", "dead"),
    "draw": ("paint", "picture"),
    "dream": ("wish", "imagine"),
    "drool": ("saliva", "mouth"),
    "drove": ("drive", "travel"),
    "dry": ("rough", "flat"),
    "efficacy": ("effective", "value"),
    "elevator": ("stairs", "staircase"),
    "empathetic": ("sympathetic", "gentle"),
    "empty": ("nil", "nothing"),
    "enemy": ("stranger", "intruder"),
    "escape": ("run", "avoid"),
    "eternal": ("always", "long"),
    "evidence": ("proof", "fact"),
    "evil": ("cruel", "nasty"),
    "exact": ("accurate", "correct"),
    "examine": ("check", "assess"),
    "excellent": ("great", "best"),
    "exhausted": ("weary", "weak"),
    "expect": ("hope", "wish"),
    "expensive": ("price", "value"),
    "explain": ("describe", "tell"),
    "explosion": ("crash", "fire"),
    "familiar": ("common", "usual"),
    "famous": ("popular", "great"),
    "far": ("away", "beyond"),
    "fast": ("quick", "hurry"),
    "fatal": ("death", "terminal"),
    "favorite": ("best", "special"),
    "final": ("last", "end"),
    "fire": ("flames", "smoke"),
    "flew": ("fly", "float"),
    "float": ("swim", "flow"),
    "flower": ("plant", "bushes"),
    "fly": ("float", "climb"),
    "fool": ("idiot", "brat"),
    "forgiven": ("pardon", "forgive"),
    "fraud": ("crime", "lie"),
    "freaks": ("weirdos", "outsider"),
    "frozen": ("cold", "ice"),
    "frustrating": ("difficult", "hard"),
    "frustration": ("anger", "stress"),
    "fun": ("game", "celebrate"),
    "funny": ("silly", "crazy"),
    "gag": ("vomit", "retching"),
    "gather": ("group", "crowd"),
    "gave": ("give", "offer"),
    "given": ("got", "offer"),
    "going": ("travel", "move"),
    "gone": ("left", "away"),
    "got": ("have", "get"),
    "gotten": ("got", "get"),
    "grateful": ("appreciative", "glad"),
    "gratitude": ("respect", "admiration"),
    "grieving": ("cry", "sadness"),
    "grimacing": ("frown", "pain"),
    "gut": ("stomach", "feel"),
    "handrail": ("fence", "staircase"),
    "hang": ("hold", "grip"),
    "hanger": ("shelf", "locker"),
    "happiness": ("cheerful", "glad"),
    "harbor": ("beach", "sea"),
    "hardly": ("almost", "less"),
    "harm": ("hurt", "wound"),
    "hate": ("detest", "anger"),
    "head": ("brain", "face"),
    "health": ("body", "medicine"),
    "heard": ("listen", "hear"),
    "heavy": ("thick", "big"),
    "hell": ("death", "agony"),
    "hidden": ("secret", "dark"),
    "hide": ("cover", "secret"),
    "hideous": ("awful", "monstrous"),
    "higher": ("tall", "above"),
    "honest": ("true", "fair"),
    "horrified": ("afraid", "shock"),
    "hospitalized": ("ill", "hospital"),
    "however": ("although", "though"),
    "humble": ("gentle", "quiet"),
    "humiliate": ("shame", "guilt"),
    "hump": ("hill", "ground"),
    "hungry": ("eat", "food"),
    "hurt": ("harm", "wound"),
    "hypocritical": ("pretend", "faking"),
    "lengthening": ("long", "grow"),
    "less": ("minimal", "little"),
    "liar": ("lie", "pretend"),
    "library": ("school", "book"),
    "lie": ("pretend", "liar"),
    "life": ("live", "lifespan"),
    "literature": ("book", "library"),
    "litter": ("garbage", "messy"),
    "longterm": ("long", "future"),
    "lost": ("gone", "left"),
    "loud": ("scream", "music"),
    "loupes": ("glass", "microscope"),
    "lucky": ("happy", "glad"),
    "lump": ("mass", "growth"),
    "made": ("create", "build"),
    "massage": ("touch", "press"),
    "material": ("cloth", "stuff"),
    "meat": ("food", "meal"),
    "milk": ("water", "drink"),
    "mirror": ("glass", "screen"),
    "misfortune": ("loss", "trouble"),
    "mock": ("laugh", "joke"),
    "monstrous": ("hideous", "scary"),
    "more": ("much", "plenty"),
    "morning": ("early", "day"),
    "multiplying": ("increase", "number"),
    # ── Color/number semantic fixes ──
    "red": ("orange", "brown"),
    "white": ("yellow", "clean"),
    "six": ("five", "eight"),
    # ── Mongolian collision fixes (synonyms share same translation) ──
    "half": ("part", "some"),           # piece/part/section all хэсэг
    "hallway": ("doorway", "lobby"),    # corridor is коридор = hallway
    "anyone": ("everybody", "everyone"),# anybody/someone all хэн нэгэн
    "goodbye": ("hello", "greet"),      # farewell/bye all баяртай
    "trustworthy": ("honest", "certain"),# dependable is найдвартай = trustworthy
    "cap": ("scarf", "coat"),           # hat/beanie all малгай
    "permission": ("agreement", "rule"),# approval/consent all зөвшөөрөл
    "beanie": ("scarf", "sweater"),     # cap/hat all малгай
    "bit": ("half", "some"),            # piece/part all хэсэг
    "tug": ("grab", "drag"),            # pull is татах = tug
    "thus": ("therefore", "however"),   # hence is иймээс = thus
    "aisle": ("corridor", "entrance"),  # hallway is коридор = corridor inter-collision
    "piece": ("half", "whole"),         # part/bit all хэсэг
    "drag": ("pull", "push"),           # tug is татах = pull inter-collision
    "farewell": ("hello", "wave"),      # goodbye/bye all баяртай
    "anybody": ("everybody", "everyone"),# anyone/someone all хэн нэгэн
    "personnel": ("employee", "team"),  # staff is ажилчид = personnel
    "hence": ("therefore", "anyway"),   # thus is иймээс = hence
}


def _find_replacement(word, collider, mongolian_map, valid, used, nm_data, used_mn=None):
    """Find a replacement distractor for one that collides on Mongolian translation.

    Strategy:
    1. Look at the collider's own near/medium — they're semantically adjacent
    2. Scan NEAR_MEDIUM for semantically adjacent words
    """
    word_mn = mongolian_map.get(word, "")
    if used_mn is None:
        used_mn = {word_mn} if word_mn else set()

    def ok(candidate):
        cand_mn = mongolian_map.get(candidate, "")
        return (candidate in valid
                and candidate != word
                and candidate not in used
                and (not cand_mn or cand_mn not in used_mn))

    # Strategy 1: collider's own near/medium
    if collider in nm_data:
        for alt in nm_data[collider]:
            if ok(alt):
                return alt

    # Strategy 2: scan all NEAR_MEDIUM values for semantically adjacent words
    for w, (n, m) in nm_data.items():
        if n == word or m == word or n == collider or m == collider:
            for alt in [w, n, m]:
                if ok(alt):
                    return alt

    return None


def _pick_far(pool, idx, used, used_mn, mongolian_map):
    """Pick a far distractor from a pool, rotating through it."""
    for _ in range(len(pool)):
        candidate = pool[idx % len(pool)]
        idx += 1
        cand_mn = mongolian_map.get(candidate, "")
        if (candidate not in used
                and (not cand_mn or cand_mn not in used_mn)):
            return candidate, idx
    return None, idx


def build():
    _load_supplements()
    NEAR_MEDIUM.update(FIXES)

    conn = sqlite3.connect(str(DB_PATH))
    valid = {r[0] for r in conn.execute("SELECT word FROM vocabulary").fetchall()}

    # Load POS categories for POS-matched far distractors
    pos_map = {}
    for r in conn.execute("SELECT word, category FROM vocabulary").fetchall():
        pos_map[r[0]] = (r[1] or "").upper()

    # Load Mongolian translations for collision detection
    mongolian_map = {}
    for r in conn.execute(
        "SELECT word, mongolian FROM vocabulary WHERE mongolian IS NOT NULL AND mongolian != ''"
    ).fetchall():
        mongolian_map[r[0]] = r[1].strip().lower()

    # Filter far pools against actual DB POS to avoid dual-POS mismatches
    def _filter_pool(pool, expected_pos):
        return [w for w in pool if expected_pos in pos_map.get(w, "")]

    far_nouns = _filter_pool(FAR_POOL_NOUN, "NOUN")
    far_verbs = _filter_pool(FAR_POOL_VERB, "VERB")
    far_adjs = [w for w in FAR_POOL_ADJ
                if "ADJ" in pos_map.get(w, "") or pos_map.get(w, "") == "ADVERB"]
    far_fallback = far_nouns + far_adjs[:15]

    # Build output with POS-matched rotated far distractors
    output = {}
    far_idx_noun = 0
    far_idx_verb = 0
    far_idx_adj = 0
    far_idx_fallback = 0
    collisions_fixed = 0
    collisions_dropped = 0

    for word in sorted(NEAR_MEDIUM.keys()):
        if word not in valid:
            continue
        near, medium = NEAR_MEDIUM[word]

        # Validate near and medium
        near = near if near in valid and near != word else None
        medium = medium if medium in valid and medium != word else None

        word_mn = mongolian_map.get(word, "")
        used = {word}

        # Track Mongolian translations to avoid showing duplicates
        used_mn = set()
        if word_mn:
            used_mn.add(word_mn)

        # Check near for Mongolian collision → replace
        if near and word_mn and mongolian_map.get(near, "") == word_mn:
            replacement = _find_replacement(word, near, mongolian_map, valid, used, NEAR_MEDIUM, used_mn)
            if replacement:
                collisions_fixed += 1
                near = replacement
            else:
                collisions_dropped += 1
                near = None

        if near:
            used.add(near)
            mn = mongolian_map.get(near, "")
            if mn:
                used_mn.add(mn)

        # Check medium for Mongolian collision → replace (against word AND near)
        if medium:
            med_mn = mongolian_map.get(medium, "")
            if med_mn and med_mn in used_mn:
                replacement = _find_replacement(word, medium, mongolian_map, valid, used, NEAR_MEDIUM, used_mn)
                if replacement:
                    collisions_fixed += 1
                    medium = replacement
                else:
                    collisions_dropped += 1
                    medium = None

        if medium:
            used.add(medium)
            mn = mongolian_map.get(medium, "")
            if mn:
                used_mn.add(mn)

        # Deduplicate: if near == medium after replacements, fix medium
        if near and medium and near == medium:
            medium = _find_replacement(word, medium, mongolian_map, valid, used, NEAR_MEDIUM, used_mn)
            if medium:
                used.add(medium)
                mn = mongolian_map.get(medium, "")
                if mn:
                    used_mn.add(mn)

        # Pick far distractor from POS-matched pool, fall back to general pool
        # Check ADVERB/ADJ before VERB since "ADVERB" contains "VERB" substring
        word_pos = pos_map.get(word, "")
        far = None
        if "ADJ" in word_pos or word_pos == "ADVERB":
            far, far_idx_adj = _pick_far(far_adjs, far_idx_adj, used, used_mn, mongolian_map)
        elif "VERB" in word_pos:
            far, far_idx_verb = _pick_far(far_verbs, far_idx_verb, used, used_mn, mongolian_map)
        elif "NOUN" in word_pos:
            far, far_idx_noun = _pick_far(far_nouns, far_idx_noun, used, used_mn, mongolian_map)

        # Fallback for unmatched POS or exhausted pool
        if far is None:
            far, far_idx_fallback = _pick_far(far_fallback, far_idx_fallback, used, used_mn, mongolian_map)

        distractors = [d for d in [near, medium, far] if d is not None]
        if distractors:
            output[word] = distractors

    print(f"Mongolian collisions fixed: {collisions_fixed}, dropped: {collisions_dropped}")

    # Report words without mappings
    translated = {r[0] for r in conn.execute(
        "SELECT word FROM vocabulary WHERE mongolian IS NOT NULL AND mongolian != ''"
    ).fetchall()}
    unmapped = translated - set(NEAR_MEDIUM.keys())
    if unmapped:
        print(f"WARNING: {len(unmapped)} translated words have no near/medium mapping")
        for word in sorted(unmapped):
            word_pos = pos_map.get(word, "")
            far = None
            if "ADJ" in word_pos or word_pos == "ADVERB":
                far, far_idx_adj = _pick_far(far_adjs, far_idx_adj, {word}, set(), mongolian_map)
            elif "VERB" in word_pos:
                far, far_idx_verb = _pick_far(far_verbs, far_idx_verb, {word}, set(), mongolian_map)
            elif "NOUN" in word_pos:
                far, far_idx_noun = _pick_far(far_nouns, far_idx_noun, {word}, set(), mongolian_map)
            if far is None:
                far, far_idx_fallback = _pick_far(far_fallback, far_idx_fallback, {word}, set(), mongolian_map)
            if far:
                output[word] = [far]

    # Write JSON
    OUT_PATH.write_text(json.dumps(output, indent=None, ensure_ascii=False))
    print(f"Wrote {len(output)} entries to {OUT_PATH}")

    # Load into DB
    total = 0
    for word, dists in output.items():
        clean = [d for d in dists if d in valid and d != word]
        if clean:
            conn.execute(
                "UPDATE vocabulary SET distractors = ? WHERE word = ?",
                (json.dumps(clean), word),
            )
            total += 1
    conn.commit()
    conn.close()
    print(f"Loaded {total} entries into database")


if __name__ == "__main__":
    build()
