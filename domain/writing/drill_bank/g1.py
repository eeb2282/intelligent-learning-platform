"""Grade 1 grammar drill bank (original, unreviewed)."""
from ..drills import D

TOPIC_NOTES = {
    "nouns": {"rule": "A noun is a naming word for a person, an animal, a place or a thing.",
              "examples": ["girl, dog, park, ball", "Omar is a boy.", "The cat sat on the mat."]},
    "verbs": {"rule": "A verb is an action word that tells what someone or something does.",
              "examples": ["run, jump, eat, sleep", "Lina reads a book.", "The bird sings."]},
    "adjectives": {"rule": "An adjective is a describing word that tells us more about a noun.",
                   "examples": ["a big dog", "a red apple", "The soft bed is warm."]},
    "capital letters": {"rule": "Use a capital letter to start a sentence, for names, and for the word I.",
                        "examples": ["The sun is hot.", "Noor and Adam play.", "Today I am happy."]},
    "full stops and question marks": {"rule": "A telling sentence ends with a full stop; an asking sentence ends with a question mark.",
                                      "examples": ["I like dates.", "Do you like dates?", "Where is Sami?"]},
    "plurals": {"rule": "Add -s to a noun to show there is more than one.",
                "examples": ["one cat, two cats", "one book, three books", "one date, four dates"]},
    "joining with and": {"rule": "The word 'and' joins words or short sentences together.",
                         "examples": ["bread and cheese", "I run and I jump.", "Huda sings and Omar claps."]},
    "pronouns": {"rule": "A pronoun takes the place of a noun: I, he, she, it, we, they.",
                 "examples": ["Omar is tall. He is tall.", "Lina has a kite. She flies it.", "Sami and I play. We play."]},
}

# (prompt, correct, wrong1, wrong2, explain); the correct answer's position is rotated below.
_ITEMS = {
    "nouns": [
        ("Which word is a naming word?", "dog", "jump", "red", "A dog is an animal, so 'dog' is a naming word."),
        ("Which word names a place?", "school", "sing", "happy", "A school is a place, so it is a naming word."),
        ("Which word names a person?", "teacher", "run", "soft", "A teacher is a person, so 'teacher' is a noun."),
        ("Which word names a thing?", "chair", "sit", "tall", "You can see a chair, so it is a thing and a noun."),
        ("Which word is a noun? 'The fish swims.'", "fish", "The", "swims", "A fish is an animal, so it is the naming word."),
        ("Which word is NOT a naming word?", "eat", "boy", "table", "'Eat' is an action; boy and table are naming words."),
        ("Which word names an animal?", "camel", "walk", "green", "A camel is an animal, so it is a noun."),
        ("Find the noun: 'Lina has a kite.'", "kite", "has", "a", "A kite is a thing, so it is the naming word."),
        ("Which is a noun?", "Amman", "quickly", "jumps", "Amman is a place, so it is a naming word."),
        ("Odd one out: which is not a noun?", "run", "bus", "bag", "Bus and bag name things; 'run' is an action."),
        ("Find two nouns: 'The girl eats an apple.'", "girl, apple", "girl, eats", "eats, an", "Girl and apple are naming words; 'eats' is an action."),
    ],
    "verbs": [
        ("Which word is an action word?", "jump", "bed", "blue", "You can jump, so it is an action word."),
        ("Which word tells what you do?", "clap", "cup", "small", "Clapping is an action, so 'clap' is a verb."),
        ("Which word is a verb?", "swim", "fish", "wet", "You can swim, so 'swim' is a verb."),
        ("Find the verb: 'Omar runs.'", "runs", "Omar", "the", "'Runs' tells what Omar does."),
        ("Find the verb: 'The bird sings.'", "sings", "bird", "The", "'Sings' is what the bird does."),
        ("Which word is NOT an action word?", "tree", "read", "write", "A tree is a thing; read and write are actions."),
        ("Which verb fits? 'Huda ___ a book.'", "reads", "red", "book", "'Reads' is the action Huda does."),
        ("Which verb fits? 'The dog ___ in the park.'", "plays", "happy", "park", "'Plays' tells what the dog does."),
        ("Find the verb: 'Sami kicks the ball.'", "kicks", "ball", "Sami", "'Kicks' is the action."),
        ("Odd one out: which is an action?", "eat", "cat", "hat", "Eat is an action; cat and hat are things."),
        ("Find the verb: 'We drink milk.'", "drink", "milk", "We", "'Drink' is what we do."),
    ],
    "adjectives": [
        ("Which word describes? 'a big car'", "big", "car", "a", "'Big' tells us what the car is like."),
        ("Which word describes the apple? 'a red apple'", "red", "apple", "a", "'Red' tells us the colour of the apple."),
        ("Which is a describing word?", "soft", "sit", "bed", "'Soft' tells us how something feels."),
        ("Which word describes the cat? 'The fluffy cat sleeps.'", "fluffy", "cat", "sleeps", "'Fluffy' tells us about the cat."),
        ("Which describing word fits? 'a ___ ice cream'", "cold", "eat", "spoon", "'Cold' describes the ice cream."),
        ("Which word is an adjective?", "tall", "run", "boy", "'Tall' tells us what a boy or tree is like."),
        ("Find the describing word: 'The sun is hot.'", "hot", "sun", "is", "'Hot' tells us about the sun."),
        ("Which word does NOT describe?", "jump", "happy", "round", "Jump is an action; happy and round describe."),
        ("Which word describes how a lemon tastes?", "sour", "cup", "peel", "'Sour' is a describing word."),
        ("Find the adjective: 'Noor has a small bag.'", "small", "bag", "has", "'Small' tells us about the bag."),
        ("Which pair has a describing word and a noun?", "tall tree", "run jump", "tree bus", "'Tall' describes the noun 'tree'."),
    ],
    "capital letters": [
        ("How should the first word of a sentence start?", "with a capital letter", "with a small letter", "with a full stop", "A sentence always starts with a capital letter."),
        ("Which word needs a capital letter? 'the cat is soft.'", "the", "cat", "soft", "The first word of a sentence needs a capital letter."),
        ("Which word is a name that needs a capital letter? 'My friend omar is kind.'", "omar", "friend", "kind", "A name like Omar starts with a capital letter."),
        ("Which one is always a capital letter?", "I", "a", "is", "The word I is always a capital letter."),
        ("Which word needs a capital letter? 'Noor and i play.'", "i", "and", "play", "The word I is always a capital letter."),
        ("Which day needs a capital letter? 'I swim on friday.'", "friday", "swim", "on", "Days of the week start with a capital letter."),
        ("Which place needs a capital letter? 'We go to amman.'", "amman", "go", "we", "Names of places start with a capital letter."),
        ("Which word does NOT need a capital letter? 'Lina and Sami eat dates.'", "dates", "Lina", "Sami", "Names need capitals, but 'dates' is a plain noun."),
        ("Which word needs a capital letter? 'Our dog is called max.'", "max", "dog", "called", "Max is a name, so it needs a capital letter."),
        ("Which name needs a capital letter? 'Huda and sami play.'", "sami", "play", "and", "Sami is a name, so it starts with a capital letter."),
        ("Which word needs a capital letter? 'Dad drove to aqaba.'", "aqaba", "drove", "to", "Aqaba is a place name, so it needs a capital letter."),
        ("How many capital letters are in 'Noor and Adam play.'?", "2", "1", "4", "Noor starts the sentence and Adam is a name: two capitals."),
    ],
    "full stops and question marks": [
        ("How does this end? 'I like milk'", ".", "?", ",", "It tells us something, so it ends with a full stop."),
        ("How does this end? 'Do you like milk'", "?", ".", ",", "It asks something, so it ends with a question mark."),
        ("Which sentence ends correctly?", "The bus is big.", "The bus is big?", "The bus is big", "A telling sentence ends with a full stop."),
        ("Which sentence ends correctly?", "Where is my hat?", "Where is my hat.", "Where is my hat", "An asking sentence ends with a question mark."),
        ("How does this end? 'Omar has a red ball'", ".", "?", "!", "It is a telling sentence, so use a full stop."),
        ("How does this end? 'Can I play'", "?", ".", ",", "It is a question, so use a question mark."),
        ("Which is a question?", "Is it hot?", "It is hot.", "The sun is hot.", "A question asks something and ends with '?'."),
        ("Which sentence is correct?", "What is your name?", "What is your name.", "what is your name", "'What' starts a question, so it ends with '?'."),
        ("Which sentence needs a full stop at the end?", "We eat lunch", "Who is that?", "Are you ready?", "Only the telling sentence needs a full stop."),
        ("Which sentence is correct?", "Lina is at school.", "Lina is at school?", "lina is at school", "It tells us something, so end with a full stop."),
        ("Which sentence is correct?", "Why is the sky blue?", "Why is the sky blue.", "Why is the sky blue,", "Why starts a question, so use '?'."),
    ],
    "plurals": [
        ("One cat, two ...", "cats", "cat", "catss", "Add -s to show more than one."),
        ("One book, two ...", "books", "book", "bookes", "Add -s to 'book' to make 'books'."),
        ("One hat, three ...", "hats", "hat", "hates", "Add -s: hats."),
        ("One tree, four ...", "trees", "tree", "treees", "Add -s: trees."),
        ("Which means MORE than one?", "dogs", "dog", "a dog", "The -s at the end means more than one."),
        ("Which means only ONE?", "pen", "pens", "pensss", "'Pen' has no -s, so it is one."),
        ("One date, five ...", "dates", "date", "datees", "Add -s: dates."),
        ("Which is right? 'I see two ___.'", "birds", "bird", "birdes", "'Two' means more than one, so add -s."),
        ("Which is right? 'Sami has three ___.'", "cars", "car", "carr", "'Three' means more than one, so use cars."),
        ("Which is right? 'I have one ___.'", "apple", "apples", "applees", "'One' means a single thing, so no -s."),
        ("Which sentence is right?", "I see two cups.", "I see two cup.", "I see two cupes.", "'Two' needs a plural: cups."),
    ],
    "joining with and": [
        ("Which word joins? 'bread ___ cheese'", "and", "is", "the", "'And' joins bread and cheese."),
        ("Which joins the words? 'cat ___ dog'", "and", "run", "big", "'And' joins two naming words."),
        ("Which is right?", "salt and pepper", "salt pepper and", "and salt pepper", "'And' goes between the two words."),
        ("Which is right?", "Omar and Lina", "Omar Lina and", "and Omar Lina", "'And' goes between the two names."),
        ("Join them: 'I run. I jump.'", "I run and I jump.", "I run. and I jump.", "I run and. I jump.", "'And' joins the two ideas in one sentence."),
        ("Which sentence uses 'and' well?", "I have a pen and a book.", "I have and a pen a book.", "I have a pen a and book.", "'And' goes between the two things."),
        ("Which word fits? 'Huda sings ___ Noor claps.'", "and", "the", "red", "'And' joins the two short sentences."),
        ("Which is right?", "Sami eats and drinks.", "Sami and eats drinks.", "Sami eats drinks and.", "'And' joins the two actions."),
        ("Join them: 'It is big. It is red.'", "It is big and red.", "It is big and. red.", "It is and big red.", "'And' joins the two describing words."),
        ("Which sentence is joined correctly?", "We play and we laugh.", "We play. and we laugh.", "We play and. we laugh.", "Put 'and' in the middle, with one full stop at the end."),
        ("Join: 'Adam has a bat. Adam has a ball.'", "Adam has a bat and a ball.", "Adam has a bat and. a ball.", "Adam has and a bat a ball.", "'And' joins the two things Adam has."),
    ],
    "pronouns": [
        ("Which word can replace 'Omar'?", "He", "She", "It", "Omar is a boy, so we say 'he'."),
        ("Which word can replace 'Lina'?", "She", "He", "They", "Lina is a girl, so we say 'she'."),
        ("Lina has a kite. ___ is red.", "It", "He", "We", "A kite is a thing, so we say 'it'."),
        ("Sami is tall. ___ is six.", "He", "She", "It", "Sami is a boy, so use 'he'."),
        ("Noor is kind. ___ helps me.", "She", "He", "It", "Noor is a girl, so use 'she'."),
        ("Omar and Sami play. ___ run fast.", "They", "He", "It", "Two people together are 'they'."),
        ("Mum and I go out. ___ walk to the shop.", "We", "They", "She", "'We' means me and other people."),
        ("Which is a pronoun?", "she", "cat", "run", "'She' takes the place of a girl's name."),
        ("The cat is soft. ___ sleeps.", "It", "She", "They", "A cat is an animal, so use 'it'."),
        ("Which sentence is right? (talking about yourself)", "I like dates.", "Me like dates.", "He like dates.", "When we talk about ourselves, we say 'I'."),
        ("Huda and Noor read. ___ like books.", "They", "We", "She", "Two girls talked about together are 'they'."),
        ("Which pronoun fits? 'Adam is my brother. ___ is nine.'", "He", "She", "They", "Adam is a boy, so use 'he'."),
    ],
}

_PRE = {"nouns": "N", "verbs": "V", "adjectives": "J", "capital letters": "C",
        "full stops and question marks": "F", "plurals": "P", "joining with and": "A", "pronouns": "R"}

DRILLS = []
_i = 0
for _topic, _items in _ITEMS.items():
    for _p, _c, _w1, _w2, _e in _items:
        _i += 1
        _pos = (_i + len(DRILLS) // 3) % 3
        _opts = [_w1, _w2]
        _opts.insert(_pos, _c)
        DRILLS.append(D(f"D1{_i:03d}", 1, _topic, _p, _opts, _pos, _e))

UNITS = []
for _n, _topic in enumerate(_ITEMS, 1):
    _title = {"nouns": "Naming words", "verbs": "Action words", "adjectives": "Describing words",
              "capital letters": "Capital letters", "full stops and question marks": "Full stops and question marks",
              "plurals": "More than one", "joining with and": "Joining with and",
              "pronouns": "I, he, she, it, we, they"}[_topic]
    _summary = TOPIC_NOTES[_topic]["rule"]
    UNITS.append({"id": f"WR-G1-G{_n:02d}", "grade": 1,
                  "strand": "Punctuation" if _topic in ("capital letters", "full stops and question marks") else "Grammar",
                  "title": _title, "summary": _summary,
                  "refs": [f"drill:{d['id']}" for d in DRILLS if d["topic"] == _topic]})
