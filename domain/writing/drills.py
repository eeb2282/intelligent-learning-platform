"""Quick grammar and punctuation drills, Grades 1-6 (original, unreviewed demo content).

Each drill is a short multiple-choice or "fix it" item with exactly one correct
option and a one-sentence, child-friendly reason. The answer is an index into
``options``; tests check structure (one answer, unique options, grade 1-6).
"""
STATUS = "unreviewed-original"

TOPICS = ("nouns", "verbs", "adjectives", "adverbs", "pronouns", "capital letters", "plurals", "tenses",
          "subject-verb agreement", "punctuation", "homophones", "apostrophes", "speech marks", "conjunctions",
          "prepositions", "relative pronouns", "active and passive", "synonyms and antonyms")


def D(did, grade, topic, prompt, options, answer, explain):
    return {"id": did, "grade": grade, "topic": topic, "prompt": prompt, "options": list(options),
            "answer": answer, "explain": explain}


DRILLS = [
    # ----- Grade 1 -----
    D("D001", 1, "nouns", "Which word is a naming word (noun)?", ["run", "apple", "happy", "quickly"], 1,
      "An apple is a thing, so 'apple' is a naming word."),
    D("D002", 1, "verbs", "Which word is an action word (verb)?", ["jump", "table", "green", "soft"], 0,
      "'Jump' is something you can do, so it is an action word."),
    D("D003", 1, "capital letters", "Which sentence is written correctly?",
      ["my name is huda.", "My name is huda.", "My name is Huda.", "my name is Huda."], 2,
      "A sentence starts with a capital letter, and a name like Huda always has one too."),
    D("D004", 1, "capital letters", "Fix it: which sentence is correct?",
      ["Sami and i like football.", "Sami and I like football.", "sami and I like football."], 1,
      "The word 'I' is always a capital letter, and so is a name."),
    D("D005", 1, "punctuation", "Which mark ends this sentence? 'Where is my bag'", [".", "?", ","], 1,
      "The sentence asks something, so it needs a question mark."),
    D("D006", 1, "punctuation", "Which mark ends this sentence? 'We ate dates after lunch'", ["?", ",", "."], 2,
      "The sentence tells us something, so it ends with a full stop."),
    D("D007", 1, "plurals", "One cat, two ...", ["cat", "cats", "cates"], 1,
      "We add -s to 'cat' to show there is more than one."),
    D("D008", 1, "adjectives", "Which word describes the ball? 'The red ball rolled away.'", ["red", "ball", "rolled", "away"], 0,
      "'Red' tells us what the ball looks like, so it is a describing word."),
    D("D009", 1, "conjunctions", "Join the sentences: 'I have a pen. I have a book.'",
      ["I have a pen and I have a book.", "I have a pen. and I have a book.", "I have a pen and. I have a book."], 0,
      "'And' joins the two ideas into one sentence with one full stop."),
    D("D010", 1, "synonyms and antonyms", "What is the opposite of 'hot'?", ["warm", "cold", "sunny", "big"], 1,
      "'Cold' means the opposite of 'hot'."),

    # ----- Grade 2 -----
    D("D011", 2, "tenses", "Yesterday we ___ in the garden.", ["play", "plays", "played", "playing"], 2,
      "'Yesterday' means it already happened, so we add -ed: played."),
    D("D012", 2, "tenses", "Last week Omar ___ to Aqaba.", ["go", "went", "goes", "goed"], 1,
      "'Go' does not take -ed; its past form is 'went'."),
    D("D013", 2, "plurals", "One box, two ...", ["boxs", "boxes", "boxies"], 1,
      "Words ending in x add -es, so we write 'boxes'."),
    D("D014", 2, "plurals", "One baby, three ...", ["babys", "babyes", "babies"], 2,
      "When a word ends in a consonant and y, we change the y to i and add -es."),
    D("D015", 2, "punctuation", "Which list has the commas in the right places?",
      ["I bought eggs, milk, and, bread.", "I bought eggs milk, and bread.", "I bought eggs, milk and bread.", "I bought, eggs, milk and bread."], 2,
      "Commas go between the things in a list, and 'and' comes before the last one."),
    D("D016", 2, "punctuation", "Which sentence shows a strong feeling?",
      ["What a huge camel!", "What a huge camel", "what a huge camel?"], 0,
      "An exclamation mark shows surprise or a strong feeling."),
    D("D017", 2, "pronouns", "Lina has a kite. ___ flies it in the park.", ["He", "She", "They", "It"], 1,
      "We use 'she' instead of a girl's name like Lina."),
    D("D018", 2, "subject-verb agreement", "The children ___ in the yard.", ["is playing", "are playing", "plays"], 1,
      "'Children' means more than one, so we use 'are'."),
    D("D019", 2, "homophones", "I have ___ hands.", ["to", "too", "two"], 2,
      "'Two' is the number 2."),
    D("D020", 2, "synonyms and antonyms", "Which word means almost the same as 'big'?", ["tiny", "large", "short", "thin"], 1,
      "'Large' and 'big' both mean of great size."),

    # ----- Grade 3 -----
    D("D021", 3, "conjunctions", "We took our umbrellas ___ it was raining.", ["because", "but", "or"], 0,
      "'Because' gives the reason we took umbrellas."),
    D("D022", 3, "conjunctions", "I wanted to go out, ___ it was too windy.", ["so", "but", "because"], 1,
      "'But' shows a contrast: we wanted one thing, but something else happened."),
    D("D023", 3, "adverbs", "Which word is an adverb? 'The tortoise walked slowly.'", ["tortoise", "walked", "slowly", "the"], 2,
      "'Slowly' tells us how the tortoise walked."),
    D("D024", 3, "prepositions", "The cat is hiding ___ the bed.", ["under", "quickly", "happy"], 0,
      "'Under' tells us where the cat is."),
    D("D025", 3, "homophones", "___ going to the market.", ["Their", "There", "They're"], 2,
      "'They're' is short for 'they are'."),
    D("D026", 3, "homophones", "The children put on ___ coats.", ["there", "their", "they're"], 1,
      "'Their' shows that the coats belong to them."),
    D("D027", 3, "speech marks", "Which sentence uses speech marks correctly?",
      ['"Come inside," said Mum.', 'Come inside, "said Mum."', '"Come inside, said Mum."'], 0,
      "Only the words Mum says go inside the speech marks."),
    D("D028", 3, "apostrophes", "Which is the short form of 'do not'?", ["dont", "do'nt", "don't"], 2,
      "The apostrophe goes where the letter o was left out."),
    D("D029", 3, "tenses", "Yesterday Yusuf ___ a picture of Petra.", ["draws", "drew", "drawed"], 1,
      "The past tense of 'draw' is 'drew'."),
    D("D030", 3, "subject-verb agreement", "My brother ___ to school by bus.", ["go", "goes", "going"], 1,
      "With one person, like 'my brother', we say 'goes'."),

    # ----- Grade 4 -----
    D("D031", 4, "apostrophes", "Which shows a bag that belongs to Sara?", ["Saras bag", "Sara's bag", "Saras' bag"], 1,
      "For one owner, we add an apostrophe and s: Sara's."),
    D("D032", 4, "apostrophes", "The ___ hats were on the shelf. (The hats belong to several girls.)",
      ["girl's", "girls'", "girls's"], 1,
      "For a plural that ends in s, the apostrophe goes after the s: girls'."),
    D("D033", 4, "homophones", "The bird flapped ___ wings.", ["its", "it's"], 0,
      "'Its' with no apostrophe means 'belonging to it'; 'it's' means 'it is'."),
    D("D034", 4, "homophones", "___ going to love this book!", ["Your", "You're", "Yore"], 1,
      "'You're' is short for 'you are'."),
    D("D035", 4, "speech marks", "Where does the question mark go?",
      ['"Are you ready" ? asked Dad.', '"Are you ready?" asked Dad.', '"Are you ready"? asked Dad.'], 1,
      "The question mark belongs to the spoken words, so it goes inside the speech marks."),
    D("D036", 4, "adverbs", "Choose the adverb: 'Lift the baby ___.'", ["gently", "gentle", "gentleness"], 0,
      "'Gently' is an adverb that tells us how to lift the baby."),
    D("D037", 4, "conjunctions", "___ it was late, we finished the puzzle.", ["Although", "Or", "So"], 0,
      "'Although' shows we finished even though it was late."),
    D("D038", 4, "punctuation", "Which sentence uses a comma correctly?",
      ["After breakfast, we walked to the mosque.", "After, breakfast we walked to the mosque.", "After breakfast we, walked to the mosque."], 0,
      "We put a comma after an opening phrase like 'After breakfast'."),
    D("D039", 4, "prepositions", "We walked ___ the bridge to the other side.", ["across", "among", "since"], 0,
      "'Across' means from one side to the other."),
    D("D040", 4, "subject-verb agreement", "Everyone in the class ___ a turn.", ["get", "gets", "getting"], 1,
      "'Everyone' counts as one, so we say 'gets'."),

    # ----- Grade 5 -----
    D("D041", 5, "relative pronouns", "My aunt, ___ lives in Irbid, grows olives.", ["which", "who", "where"], 1,
      "We use 'who' for people."),
    D("D042", 5, "relative pronouns", "The bike, ___ was blue, had a flat tyre.", ["who", "whose", "which"], 2,
      "We use 'which' for things."),
    D("D043", 5, "relative pronouns", "This is the boy ___ kite got stuck in the tree.", ["who", "whose", "which"], 1,
      "'Whose' shows that the kite belongs to the boy."),
    D("D044", 5, "relative pronouns", "Wadi Rum is a desert ___ you can see the stars clearly.", ["where", "who", "whose"], 0,
      "We use 'where' for places."),
    D("D045", 5, "tenses", "We ___ already ___ our homework.", ["has / finished", "have / finished", "have / finish"], 1,
      "With 'we', we use 'have' plus the past form: have finished."),
    D("D046", 5, "synonyms and antonyms", "Which is the more formal way to say 'get' in 'I got your letter'?",
      ["grabbed", "received", "snagged"], 1,
      "'Received' sounds more formal and polite than 'got'."),
    D("D047", 5, "synonyms and antonyms", "Which word means the opposite of 'honest'?", ["unhonest", "dishonest", "nonhonest"], 1,
      "We add the prefix 'dis' to 'honest' to make 'dishonest'."),
    D("D048", 5, "apostrophes", "The ___ toys were tidied away. (The toys belong to the children.)",
      ["childrens'", "children's", "childrens"], 1,
      "'Children' is already plural without an s, so we add an apostrophe and s."),
    D("D049", 5, "subject-verb agreement", "Neither the cat nor the dog ___ hungry.", ["is", "are", "were"], 0,
      "With 'neither ... nor', the verb matches the nearest noun, 'the dog', which is one animal."),
    D("D050", 5, "punctuation", "Which sentence uses brackets correctly?",
      ["Jerash (a city with Roman ruins) is north of Amman.", "Jerash (a city with Roman ruins is) north of Amman.",
       "(Jerash a city with Roman ruins) is north of Amman."], 0,
      "Brackets hold extra information, and the sentence still makes sense without it."),

    # ----- Grade 6 -----
    D("D051", 6, "active and passive", "Which sentence is in the passive voice?",
      ["Huda baked the bread.", "The bread was baked by Huda.", "Huda is baking bread."], 1,
      "In the passive, the thing the action happens to (the bread) comes first."),
    D("D052", 6, "active and passive", "Change to the passive: 'The wind broke the window.'",
      ["The window broke the wind.", "The window was broken by the wind.", "The wind was breaking the window."], 1,
      "The window receives the action, so it moves to the front: was broken by the wind."),
    D("D053", 6, "active and passive", "Which sentence is in the active voice?",
      ["The letter was posted by Omar.", "Omar posted the letter.", "The letter had been posted."], 1,
      "In the active voice, the doer (Omar) comes first."),
    D("D054", 6, "punctuation", "Which sentence uses a semicolon correctly?",
      ["It was getting dark; we hurried home.", "It was getting; dark we hurried home.", "It was; getting dark we hurried home."], 0,
      "A semicolon joins two complete sentences that are closely linked."),
    D("D055", 6, "punctuation", "Which sentence uses a colon correctly?",
      ["Pack three things: a hat, water and a map.", "Pack: three things a hat, water and a map.", "Pack three: things a hat, water and a map."], 0,
      "A colon can introduce a list after a complete sentence."),
    D("D056", 6, "homophones", "The rain did not ___ our plans.", ["affect", "effect"], 0,
      "'Affect' is usually the verb (to change something), and 'effect' is usually the noun."),
    D("D057", 6, "subject-verb agreement", "The box of oranges ___ heavy.", ["are", "is", "were"], 1,
      "The subject is 'the box', which is one thing, so we use 'is'."),
    D("D058", 6, "tenses", "By the time we arrived, the bus ___.", ["had left", "has leave", "leaves"], 0,
      "'Had left' shows it happened before another event in the past."),
    D("D059", 6, "synonyms and antonyms", "Choose the most precise verb: 'The tired old man ___ up the steep hill.'",
      ["went", "trudged", "zoomed"], 1,
      "'Trudged' means walked slowly with heavy steps, which fits a tired man."),
    D("D060", 6, "prepositions", "She is very good ___ drawing.", ["at", "on", "in"], 0,
      "In English we say 'good at' something."),
]

# The drill bank (domain/writing/drill_bank/) adds most of each grade's drills.
from .drill_bank import BANK_DRILLS, BANK_UNITS, TOPIC_NOTES  # noqa: E402,F401

DRILLS.extend(BANK_DRILLS)
_BY_ID = {d["id"]: d for d in DRILLS}


def get_drill(did):
    try:
        return _BY_ID[did]
    except KeyError:
        raise KeyError(did) from None


def by_grade(grade):
    return [d for d in DRILLS if d["grade"] == grade]
