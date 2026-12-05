"""Grade 2 grammar drill bank (original, unreviewed)."""
from ..drills import D

TOPIC_NOTES = {
    "plurals": {
        "rule": "Add -s to most nouns; add -es after s, x, ch, sh; change consonant + y to -ies; some plurals are irregular.",
        "examples": [
            "one dog, two dogs",
            "one city, two cities",
            "one child, two children"
        ]
    },
    "past tense": {
        "rule": "For things that already happened, add -ed to most verbs; some verbs change completely.",
        "examples": [
            "I played yesterday",
            "she ate lunch",
            "we went home"
        ]
    },
    "present tense": {
        "rule": "The present tense tells what happens now or often; with he, she or it, add -s or -es.",
        "examples": [
            "I play",
            "she plays",
            "he watches"
        ]
    },
    "exclamation marks": {
        "rule": "An exclamation mark ends a sentence that shows a strong feeling such as surprise, joy or a warning.",
        "examples": [
            "What a big camel!",
            "Hooray, we won!",
            "Watch out!"
        ]
    },
    "commas in lists": {
        "rule": "In a list, put commas between the things, and use 'and' before the last one.",
        "examples": [
            "red, blue and green",
            "I like apples, grapes and figs.",
            "Omar can run, jump and swim."
        ]
    },
    "comparing adjectives": {
        "rule": "Add -er to compare two things and -est to compare three or more.",
        "examples": [
            "taller than",
            "the tallest",
            "happier than"
        ]
    },
    "conjunctions": {
        "rule": "Conjunctions join ideas: 'and' adds, 'but' shows a difference, 'or' gives a choice, 'because' gives a reason.",
        "examples": [
            "tea and milk",
            "small but strong",
            "I stayed in because it rained."
        ]
    },
    "homophones": {
        "rule": "Homophones sound the same but have different spellings and meanings.",
        "examples": [
            "to, two, too",
            "there, their",
            "see, sea"
        ]
    }
}

DRILLS = [
    # ----- plurals -----
    D('D2001', 2, 'plurals', 'One dog, two ...', ['doges', 'dogs', 'dogies'], 1, 'Most nouns just add -s to show more than one: dogs.'),
    D('D2002', 2, 'plurals', 'One dress, two ...', ['dresss', 'dreses', 'dresses'], 2, "Words ending in s add -es, so we write 'dresses'."),
    D('D2003', 2, 'plurals', 'One brush, three ...', ['brushs', 'brushes', 'brushies'], 1, 'Words ending in sh add -es: brush, brushes.'),
    D('D2004', 2, 'plurals', 'One city, two ...', ['citys', 'cityes', 'cities'], 2, 'When a word ends in a consonant and y, change the y to i and add -es.'),
    D('D2005', 2, 'plurals', 'One church, four ...', ['churches', 'churchs', 'churchies'], 0, 'Words ending in ch add -es to make them easy to say: churches.'),
    D('D2006', 2, 'plurals', 'One puppy, two ... Which spelling is right?', ['puppys', 'puppyes', 'puppies'], 2, 'Change the y to i and add -es: puppy, puppies.'),
    D('D2007', 2, 'plurals', 'One child, two ...', ['children', 'childs', 'childrens'], 0, "'Child' is an irregular noun; its plural is 'children'."),
    D('D2008', 2, 'plurals', 'One foot, two ...', ['foots', 'feet', 'feets'], 1, "'Foot' is irregular: the plural is 'feet', with no -s."),
    D('D2009', 2, 'plurals', 'One mouse, three ...', ['mice', 'mouses', 'mices'], 0, "'Mouse' is irregular, so its plural is 'mice'."),
    D('D2010', 2, 'plurals', 'One tooth, many ...', ['tooths', 'teeth', 'teeths'], 1, "'Tooth' changes its vowels in the plural: teeth."),
    D('D2011', 2, 'plurals', 'Odd one out: which plural does NOT end in -s?', ['pens', 'dates', 'women'], 2, "'Women' is an irregular plural; the other words add -s."),
    D('D2012', 2, 'plurals', 'Fix it: which sentence is right?', ['Three childs are in the class.', 'Three children are in the class.', 'Three childrens are in the class.'], 1, "The plural of 'child' is 'children', and it already means more than one."),
    # ----- past tense -----
    D('D2013', 2, 'past tense', 'Yesterday Lina ___ her homework.', ['finish', 'finishs', 'finished'], 2, 'Yesterday means it is over, so we add -ed: finished.'),
    D('D2014', 2, 'past tense', 'Yesterday Noor ___ the window.', ['opened', 'open', 'opens'], 0, "For something that already happened, add -ed to 'open'."),
    D('D2015', 2, 'past tense', 'Yesterday it ___ in Amman.', ['rain', 'raining', 'rained'], 2, 'A past action needs -ed: rained.'),
    D('D2016', 2, 'past tense', 'Adam ___ a big lunch yesterday.', ['ate', 'eat', 'eated'], 0, "'Eat' is irregular; its past form is 'ate'."),
    D('D2017', 2, 'past tense', 'Omar ___ his bike to school last week.', ['ride', 'rode', 'rided'], 1, "'Ride' does not take -ed; the past form is 'rode'."),
    D('D2018', 2, 'past tense', 'Huda ___ a picture of a camel.', ['drew', 'draw', 'drawed'], 0, "'Draw' changes to 'drew' in the past."),
    D('D2019', 2, 'past tense', 'The baby ___ all night.', ['sleep', 'slept', 'sleeped'], 1, "'Sleep' is irregular: the past form is 'slept'."),
    D('D2020', 2, 'past tense', 'Which sentence is in the past?', ['Omar walks to the shop.', 'Omar will walk to the shop.', 'Omar walked to the shop.'], 2, "'Walked' ends in -ed, so it tells about something that already happened."),
    D('D2021', 2, 'past tense', "Which word is the past of 'see'?", ['seed', 'saw', 'sees'], 1, "'See' is irregular, and its past form is 'saw'."),
    D('D2022', 2, 'past tense', 'Fix it: which sentence is right?', ['We buyed some bread.', 'We buying some bread.', 'We bought some bread.'], 2, "'Buy' is irregular: the past form is 'bought', not 'buyed'."),
    D('D2023', 2, 'past tense', "Which word is the past of 'stop'?", ['stopped', 'stoped', 'stopping'], 0, 'For a short word like stop, double the p and add -ed: stopped.'),
    # ----- present tense -----
    D('D2024', 2, 'present tense', 'I ___ football every day.', ['plays', 'played', 'play'], 2, "With 'I' the verb stays simple: I play."),
    D('D2025', 2, 'present tense', 'She ___ football every day.', ['plays', 'play', 'played'], 0, 'With one person (she, he, it) we add -s: she plays.'),
    D('D2026', 2, 'present tense', 'Omar ___ his teeth every morning.', ['brush', 'brushes', 'brushed'], 1, 'For one person, add -es to words ending in sh: Omar brushes.'),
    D('D2027', 2, 'present tense', 'The cat ___ on the sofa.', ['sleeps', 'sleep', 'slept'], 0, "One cat is 'it', so the verb adds -s: sleeps."),
    D('D2028', 2, 'present tense', 'We ___ to school by bus.', ['goes', 'go', 'went'], 1, "With 'we' we use the simple verb: we go."),
    D('D2029', 2, 'present tense', 'My sister ___ a book every night.', ['read', 'reading', 'reads'], 2, "One sister is 'she', so we add -s: reads."),
    D('D2030', 2, 'present tense', 'Which sentence is in the present tense?', ['Huda baked bread.', 'Huda bakes bread.', 'Huda will bake bread.'], 1, "'Bakes' tells what happens now or often, so it is present."),
    D('D2031', 2, 'present tense', 'Fix it: which sentence is right?', ['He watch TV.', 'He watchs TV.', 'He watches TV.'], 2, 'Words ending in ch add -es for one person: he watches.'),
    D('D2032', 2, 'present tense', 'The birds ___ in the tree.', ['sing', 'sings', 'sang'], 0, 'Birds is more than one, so the verb has no -s: sing.'),
    D('D2033', 2, 'present tense', 'The baby ___ a lot.', ['cry', 'crys', 'cries'], 2, 'For one person, change y to i and add -es: cries.'),
    D('D2034', 2, 'present tense', 'Fix it: which sentence is right?', ['They play in the park.', 'They plays in the park.', 'They playing in the park.'], 0, "With 'they' the verb has no -s: they play."),
    # ----- exclamation marks -----
    D('D2035', 2, 'exclamation marks', "Which mark ends this sentence? 'Wow, what a big cake'", ['.', '!', '?'], 1, 'An exclamation mark shows surprise or a strong feeling.'),
    D('D2036', 2, 'exclamation marks', 'Which sentence shows excitement?', ['We won the match!', 'We won the match.', 'We won the match,'], 0, 'The exclamation mark shows how excited we feel.'),
    D('D2037', 2, 'exclamation marks', 'Which sentence should end with a full stop, not an exclamation mark?', ['What a loud noise', 'Omar has a red bag.', 'Come quickly'], 1, 'A calm sentence that just tells us something ends with a full stop.'),
    D('D2038', 2, 'exclamation marks', 'Which sentence needs an exclamation mark?', ['The bus is here', 'I like tea', 'Watch out, a car is coming'], 2, 'A warning shouted in a hurry ends with an exclamation mark.'),
    D('D2039', 2, 'exclamation marks', 'Which sentence is written correctly?', ['how tall the tower is.', 'How tall the tower is!', 'How tall the tower is?'], 1, "A sentence starts with a capital letter, and a strong feeling ends with '!'."),
    D('D2040', 2, 'exclamation marks', 'Which one is an exclamation?', ['Is it hot today?', 'It is hot today.', 'It is so hot today!'], 2, "The word 'so' and the '!' show a strong feeling."),
    D('D2041', 2, 'exclamation marks', "Which mark ends this sentence? 'Hooray, we are going to Petra'", ['!', '?', '.'], 0, "'Hooray' shows joy, so the sentence ends with an exclamation mark."),
    D('D2042', 2, 'exclamation marks', 'Which sentence is punctuated correctly?', ['Wow We! are going to Petra.', 'Wow, we are going to Petra?', 'Wow! We are going to Petra!'], 2, 'An exclamation mark can follow a surprised word or end a strong sentence.'),
    D('D2043', 2, 'exclamation marks', 'Which sentence uses the exclamation mark best?', ['The fireworks are amazing!', 'I had toast for breakfast!', 'We have two lessons today!'], 0, "Use '!' for strong feelings, not for ordinary facts."),
    D('D2044', 2, 'exclamation marks', "Which sentence should end with a question mark, not '!'?", ['Hooray, I found it', 'Where is my shoe', 'What a fun day'], 1, 'Asking something needs a question mark.'),
    D('D2045', 2, 'exclamation marks', 'Which is the best warning shout?', ['Be careful, the floor is wet!', 'The floor is made of tiles.', 'Floors are in houses.'], 0, "A warning is a strong message, so it ends with '!'."),
    # ----- commas in lists -----
    D('D2046', 2, 'commas in lists', 'Which list is right?', ['I like, apples bananas and grapes.', 'I like apples, bananas and grapes.', 'I like apples bananas, and grapes.'], 1, "Commas go between the things in a list, and 'and' comes before the last one."),
    D('D2047', 2, 'commas in lists', 'Which sentence has the commas right?', ['Noor packed, a hat a towel and a bottle.', 'Noor packed a hat a towel, and a bottle.', 'Noor packed a hat, a towel and a bottle.'], 2, "Put a comma after each item, except before 'and'."),
    D('D2048', 2, 'commas in lists', 'Which sentence is correct?', ['We visited Amman Petra, and Jerash.', 'We visited Amman, Petra and Jerash.', 'We visited, Amman, Petra and Jerash.'], 1, 'The commas separate the names in the list.'),
    D('D2049', 2, 'commas in lists', "How many commas are in this list? 'Huda bought rice, tea, sugar and salt.'", ['3', '4', '2'], 2, "Two commas separate four items; 'and' takes the place of the last comma."),
    D('D2050', 2, 'commas in lists', 'Which sentence needs commas?', ['Omar ate dates figs and nuts.', 'Omar ate dinner.', 'Omar is hungry.'], 0, 'Only a list of three or more things needs commas.'),
    D('D2051', 2, 'commas in lists', 'Which sentence is correct?', ['The soup was hot salty, and tasty.', 'The soup was, hot, salty and tasty.', 'The soup was hot, salty and tasty.'], 2, 'A list of describing words also has commas between them.'),
    D('D2052', 2, 'commas in lists', "In 'We bought pens, pencils and rulers', which word replaces the comma before the last item?", ['and', 'bought', 'pens'], 0, "'And' joins the last two things in a list."),
    D('D2053', 2, 'commas in lists', 'Which sentence is punctuated correctly?', ['Lina Noor, and Huda went swimming.', 'Lina, Noor and Huda went swimming.', 'Lina Noor and Huda, went swimming.'], 1, "A list of names uses commas, then 'and' before the last name."),
    D('D2054', 2, 'commas in lists', 'Fix it: which sentence is right?', ['On Friday we cleaned, cooked and ate.', 'On Friday we cleaned cooked, and ate.', 'On Friday, we cleaned cooked and ate.'], 0, 'Lists of actions use commas too.'),
    D('D2055', 2, 'commas in lists', 'Which sentence is correct?', ['Omar can, run jump swim, and climb.', 'Omar can run, jump, swim and climb.', 'Omar can run jump, swim and climb.'], 1, "Commas separate each action, and 'and' comes before the last."),
    D('D2056', 2, 'commas in lists', 'Which sentence has the commas in the right places?', ['Sami packed a cap a coat, a scarf, and gloves.', 'Sami, packed a cap, a coat a scarf and gloves.', 'Sami packed a cap, a coat, a scarf and gloves.'], 2, "Put a comma between each pair of things until the word 'and'."),
    # ----- comparing adjectives -----
    D('D2057', 2, 'comparing adjectives', 'A giraffe is ___ than a goat.', ['tall', 'taller', 'tallest'], 1, 'Comparing two things: add -er to the describing word.'),
    D('D2058', 2, 'comparing adjectives', 'Of the three boys, Sami is the ___.', ['fast', 'faster', 'fastest'], 2, 'Comparing three or more things: add -est.'),
    D('D2059', 2, 'comparing adjectives', 'This rope is ___ than that one.', ['longer', 'long', 'longest'], 0, 'We compare two ropes, so we add -er.'),
    D('D2060', 2, 'comparing adjectives', 'Which word compares two things?', ['small', 'smallest', 'smaller'], 2, '-er compares two things: smaller.'),
    D('D2061', 2, 'comparing adjectives', 'A bike is ___ than a car.', ['slower', 'slow', 'slowest'], 0, 'Comparing two things needs -er.'),
    D('D2062', 2, 'comparing adjectives', "Lina's cake is ___ than mine.", ['big', 'bigger', 'biggest'], 1, 'Double the g and add -er when comparing two cakes.'),
    D('D2063', 2, 'comparing adjectives', 'Today is the ___ day of the year.', ['hottest', 'hot', 'hotter'], 0, 'The most hot of all the days: double the t and add -est.'),
    D('D2064', 2, 'comparing adjectives', 'This is the ___ story in the book.', ['funny', 'funniest', 'funnier'], 1, 'Change y to i and add -est to compare many stories.'),
    D('D2065', 2, 'comparing adjectives', 'Today Noor is ___ than yesterday.', ['happyer', 'happiest', 'happier'], 2, 'Change y to i and add -er: happier.'),
    D('D2066', 2, 'comparing adjectives', 'Complete: My bag is ___ than yours.', ['heavyer', 'heavier', 'heaviest'], 1, 'Change y to i and add -er to compare two bags.'),
    D('D2067', 2, 'comparing adjectives', 'Which word compares three or more things?', ['bigger', 'smaller', 'tallest'], 2, 'Words ending in -est compare three or more things.'),
    # ----- conjunctions -----
    D('D2068', 2, 'conjunctions', 'I like tea ___ I like milk.', ['and', 'but', 'because'], 0, "'And' joins two ideas that go together."),
    D('D2069', 2, 'conjunctions', 'The sun is hot ___ the water is cold.', ['or', 'because', 'but'], 2, "'But' joins two ideas that are different."),
    D('D2070', 2, 'conjunctions', 'Do you want tea ___ juice?', ['or', 'but', 'because'], 0, "'Or' joins two choices."),
    D('D2071', 2, 'conjunctions', 'Omar stayed home ___ he was ill.', ['but', 'because', 'or'], 1, "'Because' gives the reason for something."),
    D('D2072', 2, 'conjunctions', 'I wanted to play, ___ it was raining.', ['but', 'because', 'or'], 0, "'But' shows a problem or a surprise."),
    D('D2073', 2, 'conjunctions', 'Which word joins two sentences to give a reason?', ['and', 'because', 'or'], 1, "'Because' tells why something happened."),
    D('D2074', 2, 'conjunctions', 'Which word shows a choice?', ['but', 'and', 'or'], 2, "'Or' lets us choose between things."),
    D('D2075', 2, 'conjunctions', 'Sami went to bed early ___ he was tired.', ['but', 'because', 'or'], 1, "Being tired is the reason, so we use 'because'."),
    D('D2076', 2, 'conjunctions', "Which sentence uses 'but' correctly?", ['I like dates but I like figs.', 'I like dates but because figs.', 'I like dates but I do not like figs.'], 2, "'But' joins two ideas that are different."),
    D('D2077', 2, 'conjunctions', "Which sentence uses 'because' correctly?", ['Noor wore a coat because it was cold.', 'Noor wore a coat because it was hot.', 'Noor wore a coat because she runs.'], 0, "The reason after 'because' must make sense."),
    D('D2078', 2, 'conjunctions', "Which word is a conjunction? 'Adam likes apples and pears.'", ['Adam', 'likes', 'and'], 2, "A conjunction joins words or ideas, and 'and' does that."),
    D('D2079', 2, 'conjunctions', 'You can walk ___ you can take the bus.', ['or', 'because', 'but'], 0, "We use 'or' to give two choices."),
    # ----- homophones -----
    D('D2080', 2, 'homophones', 'I have ___ apples.', ['to', 'two', 'too'], 1, "'Two' is the number 2."),
    D('D2081', 2, 'homophones', 'Omar is going ___ the park.', ['to', 'too', 'two'], 0, "'To' tells where someone is going."),
    D('D2082', 2, 'homophones', 'Can I come ___?', ['to', 'too', 'two'], 1, "'Too' means 'also'."),
    D('D2083', 2, 'homophones', 'Look over ___ by the tree.', ['their', 'them', 'there'], 2, "'There' shows a place."),
    D('D2084', 2, 'homophones', 'The children put on ___ coats.', ['there', 'their', 'they'], 1, "'Their' shows that something belongs to them."),
    D('D2085', 2, 'homophones', 'We can ___ fish in the water.', ['sea', 'seen', 'see'], 2, "'See' means to look with your eyes."),
    D('D2086', 2, 'homophones', 'We swam in the ___ at Aqaba.', ['sea', 'see', 'seed'], 0, "'Sea' is the big salty water."),
    D('D2087', 2, 'homophones', "Which word means 'also'?", ['two', 'to', 'too'], 2, "'Too' means 'also'; 'two' is a number."),
    D('D2088', 2, 'homophones', 'Which sentence is correct?', ['There is a cat on the roof.', 'Their is a cat on the roof.', 'Thare is a cat on the roof.'], 0, "'There is' tells us something is in a place."),
    D('D2089', 2, 'homophones', 'Which sentence is right?', ['Lina has too books and a pen, to.', 'Lina has two books and a pen, too.', 'Lina has to books and a pen, two.'], 1, "'Two' is the number, and 'too' means also."),
    D('D2090', 2, 'homophones', "Pick the right pair: 'Sami wants ___ go ___.'", ['to ... too', 'too ... to', 'two ... to'], 0, "'To' comes before a verb, and 'too' means also."),
]

UNITS = [
    {"id": "WR-G2-G01", "grade": 2, "strand": 'Grammar', "title": 'More than one', "summary": 'Spell plurals with -s, -es, -ies and irregular words.',
     "refs": ['drill:D2001', 'drill:D2002', 'drill:D2003', 'drill:D2004', 'drill:D2005', 'drill:D2006', 'drill:D2007', 'drill:D2008', 'drill:D2009', 'drill:D2010', 'drill:D2011', 'drill:D2012']},
    {"id": "WR-G2-G02", "grade": 2, "strand": 'Grammar', "title": 'What already happened', "summary": 'Use -ed and common irregular verbs for the past.',
     "refs": ['drill:D2013', 'drill:D2014', 'drill:D2015', 'drill:D2016', 'drill:D2017', 'drill:D2018', 'drill:D2019', 'drill:D2020', 'drill:D2021', 'drill:D2022', 'drill:D2023']},
    {"id": "WR-G2-G03", "grade": 2, "strand": 'Grammar', "title": 'Happening now', "summary": 'Match the present tense verb to who is doing it.',
     "refs": ['drill:D2024', 'drill:D2025', 'drill:D2026', 'drill:D2027', 'drill:D2028', 'drill:D2029', 'drill:D2030', 'drill:D2031', 'drill:D2032', 'drill:D2033', 'drill:D2034']},
    {"id": "WR-G2-G04", "grade": 2, "strand": 'Punctuation', "title": 'Showing strong feelings', "summary": 'Use exclamation marks for surprise, joy and warnings.',
     "refs": ['drill:D2035', 'drill:D2036', 'drill:D2037', 'drill:D2038', 'drill:D2039', 'drill:D2040', 'drill:D2041', 'drill:D2042', 'drill:D2043', 'drill:D2044', 'drill:D2045']},
    {"id": "WR-G2-G05", "grade": 2, "strand": 'Punctuation', "title": 'Lists with commas', "summary": 'Use commas to separate things in a list.',
     "refs": ['drill:D2046', 'drill:D2047', 'drill:D2048', 'drill:D2049', 'drill:D2050', 'drill:D2051', 'drill:D2052', 'drill:D2053', 'drill:D2054', 'drill:D2055', 'drill:D2056']},
    {"id": "WR-G2-G06", "grade": 2, "strand": 'Grammar', "title": 'Bigger and biggest', "summary": 'Compare things with -er and -est.',
     "refs": ['drill:D2057', 'drill:D2058', 'drill:D2059', 'drill:D2060', 'drill:D2061', 'drill:D2062', 'drill:D2063', 'drill:D2064', 'drill:D2065', 'drill:D2066', 'drill:D2067']},
    {"id": "WR-G2-G07", "grade": 2, "strand": 'Grammar', "title": 'Joining ideas', "summary": 'Join ideas with and, but, or and because.',
     "refs": ['drill:D2068', 'drill:D2069', 'drill:D2070', 'drill:D2071', 'drill:D2072', 'drill:D2073', 'drill:D2074', 'drill:D2075', 'drill:D2076', 'drill:D2077', 'drill:D2078', 'drill:D2079']},
    {"id": "WR-G2-G08", "grade": 2, "strand": 'Grammar', "title": 'Words that sound alike', "summary": 'Choose the right homophone: to, two, too, there, their, see, sea.',
     "refs": ['drill:D2080', 'drill:D2081', 'drill:D2082', 'drill:D2083', 'drill:D2084', 'drill:D2085', 'drill:D2086', 'drill:D2087', 'drill:D2088', 'drill:D2089', 'drill:D2090']},
]
