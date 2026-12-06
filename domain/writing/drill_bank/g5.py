"""Grade 5 grammar drill bank (original, unreviewed)."""
from ..drills import D

TOPIC_NOTES = {
    "relative clauses": {
        "rule": "A relative clause starts with who, which, that, whose or where and adds detail about a noun.",
        "examples": ["The girl who lives next door is Huda.", "Amman is the city where my cousins live.",
                     "I know a boy whose father is a pilot."]},
    "modal verbs": {
        "rule": "Modal verbs such as might, should, must and could show how certain, necessary or possible something is.",
        "examples": ["It might rain later. (possible)", "You must wear a seatbelt. (a rule)",
                     "You should drink water. (advice)"]},
    "perfect tenses": {
        "rule": "Perfect tenses use has, had or will have plus a past participle to link one time to another.",
        "examples": ["Omar has finished his homework.", "The film had started before we arrived.",
                     "By June, we will have lived here for a year."]},
    "commas for clauses": {
        "rule": "Put a comma after a subordinate clause that starts a sentence, and around extra information in the middle.",
        "examples": ["When the bell rang, the children left.", "Petra, which is in the south, is famous.",
                     "We left after the rain stopped."]},
    "parenthesis": {
        "rule": "Brackets, dashes or commas can wrap extra information, and the sentence must still make sense without it.",
        "examples": ["Aqaba (a port city) is in the south.", "My brother—who is nine—loves chess.",
                     "Lina, my cousin, came to tea."]},
    "formal and informal language": {
        "rule": "Formal language is polite and careful, for letters and speeches; informal language is relaxed, for friends.",
        "examples": ["Formal: I would be grateful for your help.", "Informal: Thanks a lot for your help!",
                     "Formal: May I borrow a pen, please?"]},
    "prefixes and suffixes": {
        "rule": "A prefix (un-, dis-, mis-, re-) goes at the start of a word and a suffix (-ful, -less, -ness, -ment) goes at the end, changing its meaning.",
        "examples": ["un + happy = unhappy", "care + less = careless", "enjoy + ment = enjoyment"]},
    "subject-verb agreement": {
        "rule": "The verb must agree with the real subject: everyone, each of and a team (as one group) take a singular verb.",
        "examples": ["Everyone is ready.", "Each of the boys has a bag.", "The box of dates is on the table."]},
}

_POS = [1, 3, 0, 2]
DRILLS = []


def Q(topic, prompt, correct, wrongs, explain):
    """Add a drill; the correct option is placed in a rotating position so answers are spread out."""
    n = len(DRILLS) + 1
    pos = _POS[(n + n // 4) % 4]
    opts = list(wrongs)
    opts.insert(pos, correct)
    DRILLS.append(D(f"D5{n:03d}", 5, topic, prompt, opts, pos, explain))


# ----- relative clauses (12) -----
T = "relative clauses"
Q(T, "Which word is NOT a relative pronoun?", "because", ["who", "whose", "which"],
  "Who, whose and which start relative clauses, but 'because' starts a different kind of clause.")
Q(T, "The girl ___ lives next door is my friend.", "who", ["which", "whose", "where"],
  "We use 'who' for a person who does the action.")
Q(T, "This is the book ___ I borrowed from the library.", "which", ["who", "whose", "where"],
  "We use 'which' for a thing.")
Q(T, "Amman is the city ___ my grandparents live.", "where", ["who", "whose", "which"],
  "We use 'where' to talk about a place.")
Q(T, "I know a boy ___ father is a pilot.", "whose", ["who", "where", "which"],
  "'Whose' shows that something belongs to the person.")
Q(T, "The mosque ___ we visited in Jerash was very old.", "that", ["who", "whose", "where"],
  "'That' can start a relative clause about a thing.")
Q(T, "Which sentence uses a relative pronoun correctly?", "The doctor who helped Noor was kind.",
  ["The doctor which helped Noor was kind.", "The doctor where helped Noor was kind.", "The doctor whose helped Noor was kind."],
  "A doctor is a person, so we use 'who'.")
Q(T, "Which part is the relative clause? 'The cake that Huda baked was delicious.'", "that Huda baked",
  ["The cake", "was delicious", "Huda baked was"],
  "'That Huda baked' starts with 'that' and tells us more about the cake.")
Q(T, "Which sentence joins 'Lina has a cat. The cat likes fish.' best?", "Lina has a cat which likes fish.",
  ["Lina has a cat what likes fish.", "Lina has a cat whose likes fish.", "Lina has a cat where likes fish."],
  "A cat is an animal, so we join with 'which'.")
Q(T, "Wadi Rum is a desert ___ visitors can ride camels.", "where", ["whose", "who", "which"],
  "The clause tells us about a place, so we use 'where'.")
Q(T, "The teacher ___ class won the quiz was very proud.", "whose", ["who", "which", "where"],
  "The class belongs to the teacher, so we need 'whose'.")
Q(T, "Which sentence contains a relative clause?", "Sami, who is ten, plays chess.",
  ["Sami plays chess on Fridays.", "Sami and Omar play chess.", "After lunch, Sami plays chess."],
  "'Who is ten' starts with 'who' and gives extra detail about Sami.")

# ----- modal verbs (11) -----
T = "modal verbs"
Q(T, "Which sentence uses a modal verb?", "Lina might visit Petra.",
  ["Lina visited Petra.", "Lina is visiting Petra.", "Lina has visited Petra."],
  "'Might' is a modal verb that shows something is possible.")
Q(T, "You ___ wear a seatbelt in the car. It is the law.", "must", ["might", "could", "would"],
  "'Must' shows something is necessary or a rule.")
Q(T, "Look at the dark clouds. It ___ rain later, so take an umbrella.", "might", ["must", "need", "shall"],
  "'Might' shows that something is possible but not certain.")
Q(T, "You look tired. You ___ go to bed early. (friendly advice)", "should", ["can't", "mustn't", "might"],
  "'Should' is used to give advice.")
Q(T, "When I was five, I ___ already read short books.", "could", ["must", "should", "might"],
  "'Could' shows an ability in the past.")
Q(T, "He should ___ his homework now.", "do", ["does", "did", "doing"],
  "After a modal verb we use the plain verb, so 'should do'.")
Q(T, "Which sentence is correct?", "She could swim when she was four.",
  ["She can to swim when she was four.", "She coulds swim when she was four.", "She could swimming when she was four."],
  "A modal verb is followed by a plain verb and never takes -s or 'to'.")
Q(T, "Which sentence is a warning?", "You mustn't touch the hot oven.",
  ["You might touch the hot oven.", "You could touch the hot oven.", "You can touch the hot oven."],
  "'Mustn't' tells us something is not allowed or is dangerous.")
Q(T, "Which sentence means the speaker is almost sure?", "Noor must be home; her shoes are by the door.",
  ["Noor might be home.", "Noor could be home.", "Noor may be home."],
  "'Must' shows we are nearly certain; might, could and may show less certainty.")
Q(T, "Which is the most polite request?", "Could you open the window, please?",
  ["Open the window.", "You must open the window.", "You open the window."],
  "'Could you ... please?' is a polite way to ask.")
Q(T, "Which sentence is the most certain?", "Adam must have left; his bag has gone.",
  ["Adam might have left.", "Adam could have left.", "Adam should have left."],
  "'Must have' shows the speaker is nearly sure from the evidence.")

# ----- perfect tenses (11) -----
T = "perfect tenses"
Q(T, "Huda ___ finished her homework.", "has", ["have", "is", "was"],
  "Huda is one person, so the present perfect uses 'has' plus a past participle.")
Q(T, "They have ___ to Aqaba twice.", "been", ["went", "go", "going"],
  "'Have been to' tells about a visit that is finished.")
Q(T, "Which sentence is in the present perfect?", "Omar has eaten his lunch.",
  ["Omar ate his lunch.", "Omar will eat his lunch.", "Omar was eating his lunch."],
  "The present perfect is 'has' or 'have' plus a past participle.")
Q(T, "By the time we arrived, the film ___ already started.", "had", ["has", "have", "will have"],
  "The film started before we arrived, so we use the past perfect with 'had'.")
Q(T, "Sami has ___ his bike to school.", "ridden", ["rode", "rided", "riding"],
  "The past participle of 'ride' is 'ridden'.")
Q(T, "Which sentence is correct?", "She has written a story.",
  ["She has wrote a story.", "She have written a story.", "She had write a story."],
  "'Has' needs the past participle 'written', not 'wrote'.")
Q(T, "Before Lina went to bed, she ___ her teeth.", "had brushed", ["has brushed", "will have brushed", "brushing"],
  "Brushing happened before another past action, so we use 'had brushed'.")
Q(T, "By the end of Ramadan, Adam ___ the whole book.", "will have read", ["has read", "had read", "reads"],
  "The action will be complete by a future time, so we use 'will have' plus a past participle.")
Q(T, "Which verb phrase is in the future perfect?", "will have finished", ["had finished", "has finished", "will finish"],
  "The future perfect is 'will have' plus a past participle.")
Q(T, "Noor ___ her keys, so she could not open the door.", "had lost", ["has lost", "will have lost", "losing"],
  "The keys were lost before Noor found she could not open the door, so we use the past perfect.")
Q(T, "By tomorrow evening, the builders ___ the wall.", "will have finished", ["had finished", "have finished", "finishing"],
  "'By tomorrow evening' is a future time, so we use 'will have finished'.")

# ----- commas for clauses (11) -----
T = "commas for clauses"
Q(T, "Which sentence is punctuated correctly?", "When the bell rang, the children went out.",
  ["When the bell rang the children, went out.", "When, the bell rang the children went out.", "When the bell, rang the children went out."],
  "A comma goes after the clause that starts the sentence.")
Q(T, "Which sentence has the comma in the right place?", "After we ate dinner, we washed the dishes.",
  ["After we ate, dinner we washed the dishes.", "After we ate dinner we washed, the dishes.", "After, we ate dinner we washed the dishes."],
  "The comma comes after the whole 'After we ate dinner' clause.")
Q(T, "Which sentence is correct?", "We washed the dishes after we ate dinner.",
  ["We washed, the dishes after we ate dinner.", "We, washed the dishes after we ate dinner.", "We washed the dishes after, we ate dinner."],
  "When the clause comes last we do not need a comma, and a comma in the wrong place breaks the sentence.")
Q(T, "Which sentence is punctuated correctly?", "Because it was late, we went home.",
  ["Because it was late we, went home.", "Because it was, late we went home.", "Because it was late we went, home."],
  "The comma separates the opening clause from the main clause.")
Q(T, "Which sentence puts commas round the extra information?", "My uncle, who lives in Irbid, is a teacher.",
  ["My uncle, who lives in Irbid is a teacher.", "My uncle who, lives in Irbid, is a teacher.", "My uncle who lives, in Irbid is a teacher."],
  "Extra information needs a comma before and after it.")
Q(T, "Which sentence is correct?", "Although it was raining, Lina walked to school.",
  ["Although it was raining Lina, walked to school.", "Although, it was raining Lina walked to school.", "Although it was, raining Lina walked to school."],
  "The comma goes after the 'Although' clause, before the main clause.")
Q(T, "Which sentence is punctuated correctly?", "Petra, which is in the south of Jordan, is famous.",
  ["Petra which is in the south of Jordan, is famous.", "Petra, which is in the south, of Jordan is famous.", "Petra which, is in the south of Jordan is famous."],
  "Both commas are needed round 'which is in the south of Jordan'.")
Q(T, "As soon as Dad parked the car we ran inside. Where does the missing comma go?", "after 'car'",
  ["after 'Dad'", "after 'parked'", "after 'ran'"],
  "The comma goes after the opening clause 'As soon as Dad parked the car'.")
Q(T, "In which sentence are commas NOT needed?", "The boy who won the prize is my cousin.",
  ["Omar who won the prize is my cousin.", "Jerash which is in the north is very old.", "Mount Nebo which is near Madaba has a great view."],
  "'Who won the prize' tells us which boy, so it is not extra information and needs no commas.")
Q(T, "Which sentence has all its commas in the right places?", "Once the sun had set, the family, who had been fasting all day, sat down to eat.",
  ["Once the sun had set the family, who had been fasting all day sat down to eat.",
   "Once the sun had set, the family who had been fasting all day, sat down to eat.",
   "Once the sun had set the family who had been fasting all day sat down to eat."],
  "One comma ends the opening clause and a pair of commas wraps the extra information.")
Q(T, "Which sentence is punctuated correctly?", "Unless you hurry, we will miss the bus.",
  ["Unless you hurry we will, miss the bus.", "Unless, you hurry we will miss the bus.", "Unless you, hurry we will miss the bus."],
  "The comma goes after the opening 'Unless' clause.")

# ----- parenthesis (11) -----
T = "parenthesis"
Q(T, "What do brackets do in a sentence?", "They add extra information.",
  ["They end the sentence.", "They show a question.", "They join two words."],
  "Brackets wrap extra information that can be taken out.")
Q(T, "Which sentence uses brackets correctly?", "Aqaba (a port city) is in the south.",
  ["Aqaba (a port city is in the south.", "Aqaba a port city) is in the south.", "(Aqaba a port) city is in the south."],
  "Brackets come in a pair, one before and one after the extra information.")
Q(T, "Which pair of marks can NOT be used for parenthesis?", "full stops", ["commas", "brackets", "dashes"],
  "Commas, brackets and dashes wrap extra information; full stops end sentences.")
Q(T, "Which words are the parenthesis? 'Our trip (it took two hours) was fun.'", "it took two hours",
  ["Our trip", "was fun", "trip it took"],
  "The words inside the brackets are the extra information.")
Q(T, "Which sentence uses dashes correctly?", "My brother—who is nine—loves chess.",
  ["My brother—who is nine loves chess—.", "My—brother who is nine loves—chess.", "My brother who—is nine—loves chess."],
  "A pair of dashes goes round the extra information.")
Q(T, "Which part could be removed? 'The camels (which are very tall) walked slowly.'", "(which are very tall)",
  ["The camels", "walked slowly", "The camels walked"],
  "The sentence still makes sense without the bracketed words.")
Q(T, "Which words are the parenthesis? 'The museum—which opened last year—is huge.'", "which opened last year",
  ["The museum", "is huge", "opened last year is"],
  "The words between the dashes are the extra information.")
Q(T, "Which sentence puts the brackets in the right place?", "We visited Wadi Rum (a desert in the south) last spring.",
  ["We visited (Wadi Rum a desert) in the south last spring.", "We visited Wadi Rum a desert (in the south last) spring.", "(We visited Wadi Rum) a desert in the south last spring."],
  "The brackets wrap just the extra information 'a desert in the south'.")
Q(T, "Which sentence has the dashes in the right place?", "Sami—who always forgets his hat—wore it today.",
  ["Sami who—always forgets his hat wore—it today.", "Sami—who always forgets—his hat wore it today.", "Sami who always forgets—his hat—wore it today."],
  "Both dashes must go round the whole extra part, 'who always forgets his hat'.")
Q(T, "Which sentence puts the full stop in the right place?", "We left early (at six o'clock).",
  ["We left early (at six o'clock.)", "We left early. (at six o'clock)", "We left (early. at six o'clock)"],
  "When brackets sit inside a sentence, the full stop goes after the closing bracket.")
Q(T, "Which sentence has the dashes in the right place?", "Noor's best friend—Huda—lives nearby.",
  ["Noor's best friend—Huda lives nearby.", "Noor's—best friend Huda—lives nearby.", "Noor's best—friend Huda lives—nearby."],
  "The pair of dashes wraps only the extra name 'Huda'.")

# ----- formal and informal language (11) -----
T = "formal and informal language"
Q(T, "Which sentence is formal?", "I am writing to ask about the school trip.",
  ["Hey! Wanna hear about the trip?", "Guess what, the trip is happening!", "So, like, the trip is on."],
  "Formal language is polite and complete, with no slang.")
Q(T, "Which word is more formal than 'kids'?", "children", ["kiddos", "little guys", "nippers"],
  "'Children' is the standard, formal word.")
Q(T, "Which greeting suits a letter to the head teacher?", "Dear Mr Khalid,", ["Hiya Khalid!", "Yo boss!", "Hey you,"],
  "A letter to a head teacher begins politely with 'Dear' and a title.")
Q(T, "Which sentence is informal?", "I'm gonna grab some snacks.",
  ["I am going to buy some snacks.", "I shall purchase some snacks.", "I intend to buy some snacks."],
  "'Gonna' and 'grab' are casual words used between friends.")
Q(T, "Which is the most formal way to ask for a pen?", "May I borrow a pen, please?",
  ["Gimme a pen.", "Got a pen I can nab?", "Pen, quick!"],
  "'May I ... please?' is polite and formal.")
Q(T, "Which ending suits a formal letter?", "Yours sincerely, Huda Ahmad", ["Cheers, H", "Bye!!", "Laters!"],
  "'Yours sincerely' is the formal way to end a letter.")
Q(T, "Which message suits a text to a friend?", "Wanna come to the park later?",
  ["I would be grateful if you could attend the park.", "Your presence at the park is requested.", "Kindly confirm your attendance at the park."],
  "A short, relaxed message is fine between friends.")
Q(T, "Which is the formal version of 'Thanks a bunch for the help!'?", "Thank you very much for your assistance.",
  ["Thanks heaps for the help!", "Cheers for the help, mate!", "Thanks loads, you rock!"],
  "Formal language avoids slang and uses full, polite words.")
Q(T, "Which opening suits a speech to the whole school?", "Good morning, everyone. Today I would like to talk about kindness.",
  ["Yo guys, so basically kindness is cool.", "Hey, listen up, kindness stuff.", "Okay so, like, kindness."],
  "A speech to a large audience should sound polite and clear.")
Q(T, "Which words do NOT fit in this formal letter? 'I would like to request a refund; the toy was totally rubbish.'", "totally rubbish",
  ["would like", "request", "refund"],
  "'Totally rubbish' is casual; a formal letter would say 'faulty' or 'of poor quality'.")
Q(T, "Which word is the most formal way to say 'help'?", "assist", ["lend a hand", "back up", "chip in"],
  "'Assist' is the formal word; the others are everyday phrases.")

# ----- prefixes and suffixes (12) -----
T = "prefixes and suffixes"
Q(T, "Add un- to 'happy'. The new word is ___.", "unhappy", ["dishappy", "mishappy", "rehappy"],
  "The prefix un- means 'not', so un + happy = unhappy.")
Q(T, "Add dis- to 'agree'. The new word is ___.", "disagree", ["unagree", "misagree", "reagree"],
  "Dis- means 'the opposite of', so dis + agree = disagree.")
Q(T, "mis + spell = ___", "misspell", ["mispell", "dispell", "respell"],
  "Mis- means 'wrongly'; the word keeps both s letters: mis + spell = misspell.")
Q(T, "To build something again we ___ it.", "rebuild", ["unbuild", "disbuild", "misbuild"],
  "The prefix re- means 'again'.")
Q(T, "care + ful = ___", "careful", ["carefull", "carless", "carement"],
  "The suffix -ful means 'full of', and it is spelled with one l.")
Q(T, "Which word means 'without hope'?", "hopeless", ["hopeful", "hopeness", "hopement"],
  "The suffix -less means 'without'.")
Q(T, "kind + ness = ___", "kindness", ["kindful", "kindless", "kindment"],
  "The suffix -ness turns an adjective into a noun: kind becomes kindness.")
Q(T, "enjoy + ment = ___", "enjoyment", ["enjoyness", "enjoyful", "enjoyless"],
  "The suffix -ment turns a verb into a noun: enjoy becomes enjoyment.")
Q(T, "Which word has a prefix?", "disagree", ["bottle", "dinner", "table"],
  "'Disagree' starts with the prefix dis-; the other words have no prefix.")
Q(T, "happy + ness = ___", "happiness", ["happyness", "happines", "happinness"],
  "When a word ends in a consonant and y, change the y to i before adding -ness.")
Q(T, "Which word is the opposite of 'honest'?", "dishonest", ["unhonest", "mishonest", "rehonest"],
  "The prefix dis- makes 'honest' mean its opposite: dishonest.")
Q(T, "Adam ___ the sign, so he took the wrong road. (read it wrongly)", "misread", ["unread", "disread", "reread"],
  "The prefix mis- means 'wrongly', so 'misread' means read incorrectly.")

# ----- subject-verb agreement (11) -----
T = "subject-verb agreement"
Q(T, "Everyone ___ excited about the trip.", "is", ["are", "were", "have"],
  "'Everyone' is singular, so it takes 'is'.")
Q(T, "Omar and Sami ___ cousins.", "are", ["is", "am", "be"],
  "Two people joined by 'and' are plural, so we use 'are'.")
Q(T, "The children in the class ___ reading.", "are", ["is", "was", "has"],
  "The subject is 'children', which is plural, so we use 'are'.")
Q(T, "Each of the boys ___ a bag.", "has", ["have", "are", "do"],
  "'Each' is singular, so we use 'has'.")
Q(T, "One of my friends ___ in Jerash.", "lives", ["live", "living", "are living"],
  "The subject is 'one', which is singular, so the verb ends in -s.")
Q(T, "The box of dates ___ on the table.", "is", ["are", "were", "have"],
  "The subject is 'box', not 'dates', so we use 'is'.")
Q(T, "Everybody in the hall ___ quiet right now.", "is", ["are", "am", "were"],
  "'Everybody' is singular, so we use 'is'.")
Q(T, "Which sentence is correct?", "The team is proud of its win.",
  ["The team are proud of its win.", "The team were proud of its win.", "The team am proud of its win."],
  "A team acting as one group takes a singular verb, matching 'its'. In British English a plural verb with 'their' is also fine; just keep the verb and pronoun matching.")
Q(T, "A flock of birds ___ over the valley.", "flies", ["fly", "flying", "flown"],
  "The subject is 'flock', which is singular, so the verb is 'flies'.")
Q(T, "The price of the apples ___ gone up.", "has", ["have", "are", "were"],
  "The subject is 'price', which is singular, so we use 'has'.")
Q(T, "Which sentence is correct?", "Each of the students has finished the test.",
  ["Each of the students have finished the test.", "Each of the students are finished the test.", "Each of the students finish the test."],
  "'Each of' is followed by a singular verb, so 'has finished'.")

_IDS = {}
for _d in DRILLS:
    _IDS.setdefault(_d["topic"], []).append("drill:" + _d["id"])

_UNIT_INFO = [
    ("relative clauses", "Adding detail with who, which, whose and where", "Use relative clauses to add detail about a noun."),
    ("modal verbs", "Might, should, must and could", "Choose modal verbs to show possibility, advice and rules."),
    ("perfect tenses", "Has, had and will have", "Use the perfect tenses to link times together."),
    ("commas for clauses", "Commas for clauses", "Place commas after opening clauses and around extra information."),
    ("parenthesis", "Brackets and dashes", "Add extra information with brackets, dashes and commas."),
    ("formal and informal language", "Formal and informal language", "Choose the right tone for a friend, a letter or a speech."),
    ("prefixes and suffixes", "Prefixes and suffixes", "Change words with un-, dis-, mis-, re-, -ful, -less, -ness and -ment."),
    ("subject-verb agreement", "Tricky subjects", "Match the verb to tricky subjects like everyone, each of and the team."),
]
UNITS = [
    {"id": f"WR-G5-G{i:02d}", "grade": 5, "strand": "Punctuation" if t in ("commas for clauses", "parenthesis") else "Grammar",
     "title": title, "summary": summary, "refs": _IDS[t]}
    for i, (t, title, summary) in enumerate(_UNIT_INFO, 1)
]
