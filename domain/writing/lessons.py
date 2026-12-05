"""Sentence-to-paragraph writing micro-lessons (original, unreviewed demo content).

Each lesson follows the Charter §12 loop: one skill -> model -> brief explanation ->
child writes -> what works -> one next improvement -> revise -> model answer only
after a revision -> later, an unfamiliar prompt checks the skill independently.
Model sentences are original illustrative examples, not authentic student samples,
and carry no grade-level claim.
"""
CONTENT_VERSION = "ILP-WRITE-content-0.3"
STATUS = "unreviewed-original"
RUBRIC_VERSION = "ILP-WRITE-rubric-provisional-1"

CONVENTIONS = ("capital_start", "end_punctuation")


BAND_OF_GRADE = {1: "A", 2: "A", 3: "B", 4: "B", 5: "C", 6: "C"}


def L(lid, title, band, focus, goal, before, after, why, prompts, independent, hints, model, base=None, banned=(), grade=None):
    lesson = dict(id=lid, title=title, band=band, focus=tuple(focus), goal=goal, before=before, after=after, why=why,
                  prompts=tuple(prompts), independent=tuple(independent), hints=tuple(hints), model=model,
                  base=base, banned=tuple(banned))
    if grade is not None:
        lesson["grade"] = grade
    return lesson


LESSONS = [
    L("W1", "Capital letters and full stops", "A", ["capital_start", "end_punctuation"],
      "Start with a capital letter and end with a full stop, question mark or exclamation mark.",
      "my cat sleeps on the bed", "My cat sleeps on the bed.",
      "The capital letter shows where a sentence starts, and the full stop shows where it ends. Readers know when to pause.",
      ["Write one sentence about your favourite animal.", "Write one sentence about what you ate for breakfast."],
      ["Write one sentence about something you can see out of a window."],
      ["Look at the very first letter. Is it a capital?", "Look at the very end. Is there a . ! or ?", "Capital at the start, full stop at the end."],
      "The little bird hops across the grass."),
    L("W2", "Complete sentences", "A", ["complete_sentence", "capital_start", "end_punctuation"],
      "Write a sentence that says WHO (or what) and WHAT THEY DO.",
      "The big brown dog.", "The big brown dog chased the ball.",
      "'The big brown dog' tells us who, but not what happens. Adding the action word 'chased' makes a complete idea.",
      ["Finish this idea as a sentence: 'My little brother...'", "Write a sentence about a bird."],
      ["Write a complete sentence about rain."],
      ["Who is your sentence about?", "What does that person or thing DO?", "Try: [who] + [action word] + [more]."],
      "My little brother builds tall towers with blocks."),
    L("W3", "Add where and when", "B", ["detail_where_when"],
      "Expand a short sentence by adding where and/or when it happens.",
      "The dog barked.", "Every evening, the dog barked at the moon from the back garden.",
      "Short sentences are clear but can feel empty. Saying where and when helps the reader picture the scene.",
      ["Expand this sentence: 'The children played.'", "Expand this sentence: 'The car stopped.'"],
      ["Expand this sentence: 'The cat waited.'"],
      ["Where did it happen?", "When did it happen? (morning, after school, during the storm...)", "Add a 'where' phrase like 'under the tree' or 'beside the river'."],
      "After school, the children played football in the dusty park.", base="The children played."),
    L("W4", "Precise verbs", "B", ["precise_verbs"],
      "Replace a general verb with a precise one that shows exactly how something happened.",
      "The boy went across the road.", "The boy dashed across the road.",
      "'Went' tells us he moved; 'dashed' shows he moved fast and in a hurry. One precise verb can replace several words.",
      ["Improve this sentence: 'The girl went up the hill.'", "Improve this sentence: 'The man said something.'"],
      ["Improve this sentence: 'The cat got onto the wall.'"],
      ["Which word is the verb (the action)?", "How exactly did it happen: fast, slow, quiet, loud?", "Try verbs like trudged, sprinted, whispered, scrambled."],
      "The girl trudged up the steep hill."),
    L("W5", "Sensory details", "B", ["sensory_detail"],
      "Include at least one detail we could hear, smell, touch, taste or see.",
      "We were at the beach.", "Salty wind stung our faces as the waves crashed onto the beach.",
      "Senses pull the reader into the scene. The reader can almost feel the wind and hear the waves.",
      ["Write one sentence about a kitchen at dinner time.", "Write one sentence about a busy market."],
      ["Write one sentence about a forest after rain."],
      ["Close your eyes and imagine the place.", "What can you hear? What can you smell?", "Add one sound or smell word to your sentence."],
      "The sweet smell of baking bread drifted from the warm kitchen."),
    L("W6", "Similes", "B", ["simile"],
      "Compare two things using 'like' or 'as ... as' to make a picture in the reader's mind.",
      "The snow was white.", "The snow was as white as fresh paper.",
      "A simile compares two different things that share a quality. A good simile is surprising but makes sense.",
      ["Write a sentence with a simile about the moon.", "Write a sentence with a simile about a fast runner."],
      ["Write a sentence with a simile about a storm."],
      ["What is special about the thing you're describing?", "What else has that same quality?", "Try: 'The ___ was as ___ as ___' or '___ like a ___'."],
      "The moon hung in the sky like a silver coin."),
    L("W7", "Combining sentences", "B", ["combined_sentence"],
      "Join two short sentences into one, using a joining word that shows how the ideas connect.",
      "It was raining. We stayed inside.", "Because it was raining, we stayed inside.",
      "Joining words show the link between ideas: 'because' gives a reason, 'but' shows a contrast, 'so' shows a result.",
      ["Combine: 'I was hungry. I made a sandwich.'", "Combine: 'The test was hard. I kept trying.'"],
      ["Combine: 'The bell rang. Everyone ran outside.'"],
      ["How are the two ideas connected: reason, contrast or result?", "Pick a joining word: because, but, so, when, although.", "Write ONE sentence with one full stop."],
      "I was hungry, so I made a sandwich."),
    L("W8", "Show, don't tell", "C", ["show_not_tell"],
      "Show a feeling through actions, body language or speech instead of naming it.",
      "Sam was nervous.", "Sam tapped his pencil against the desk and glanced at the clock for the third time.",
      "Telling names the feeling. Showing gives clues so the reader works it out, which makes the writing more vivid.",
      ["Show (don't tell): 'Lina was excited.'", "Show (don't tell): 'The old man was tired.'"],
      ["Show (don't tell): 'Omar was angry.'"],
      ["Don't use the feeling word at all.", "What would the person's hands, face or voice do?", "Add one action and one detail you could see."],
      "Lina bounced on her toes and kept checking the door every few seconds.", banned=("excited", "nervous", "tired", "angry")),
    L("W9", "Vary sentence openings", "C", ["varied_openings"],
      "Write three sentences that each start in a different way.",
      "I woke up. I ate breakfast. I went to school.",
      "As the sun rose, I dragged myself out of bed. After a quick breakfast, I grabbed my bag. Minutes later, I was racing to school.",
      "When every sentence starts the same way, writing sounds repetitive. Different openings create rhythm.",
      ["Write three sentences about your morning, each starting differently.", "Write three sentences about a football match, each starting differently."],
      ["Write three sentences about a trip, each starting differently."],
      ["Look at the first word of each sentence.", "Try starting with a time ('After lunch,'), a place ('Under the bridge,') or an -ing word ('Laughing,').", "No two sentences should start with the same word."],
      "As the whistle blew, the crowd fell silent. Racing down the wing, Karim spotted a gap. Seconds later, the ball hit the net."),
    L("W10", "Building a paragraph", "C", ["paragraph_shape", "transitions"],
      "Write a paragraph with a topic sentence, supporting details linked by transitions, and a closing sentence.",
      "Dogs are good pets. They are fun.",
      "Dogs make loyal companions. First, they greet you happily every time you come home. They also encourage you to go outside, because they need daily walks. Finally, many dogs can be trained to help people. For these reasons, a dog can be a wonderful friend.",
      "A topic sentence tells the reader what the paragraph is about. Transitions guide them through your reasons. The closing sentence ties it together.",
      ["Write a paragraph explaining why your favourite season is the best.", "Write a paragraph about a skill you would like to learn and why."],
      ["Write a paragraph explaining what makes a good friend."],
      ["Start with one sentence that states your main idea.", "Give two or three reasons, using words like first, also, finally.", "End with a sentence that sums up your idea."],
      "Winter is the best season. First, ... (your own reasons) ... For all these reasons, winter is my favourite."),
]

# Grades for the first ten lessons (bands unchanged: A = grades 1-2, B = 3-4, C = 5-6).
_GRADES_V01 = {"W1": 1, "W2": 1, "W3": 3, "W4": 4, "W5": 3, "W6": 4, "W7": 3, "W8": 6, "W9": 5, "W10": 5}
for _lesson in LESSONS:
    _lesson["grade"] = _GRADES_V01[_lesson["id"]]

LESSONS += [
    # ----- Grade 1 -----
    L("W11", "Capital letters for names and I", "A", ["capital_names_I", "end_punctuation"],
      "Use a capital letter for names of people, places and days, and for the word 'I'.",
      "on friday sara and i went to the park.", "On Friday, Sara and I went to the park.",
      "Names are special words, so they always wear a capital letter. The word 'I' is always a capital too, even in the middle of a sentence.",
      ["Write a sentence about you and a friend. Use your friend's name.", "Write a sentence about a place you have visited. Write the name of the place."],
      ["Write a sentence about what you and your family do on Friday."],
      ["Find the word I. Is it a capital letter?", "Find every name of a person or a place. Does each one start with a capital?", "Days of the week, like Friday, need a capital letter too."],
      "My friend Omar and I fed the ducks in Amman.", grade=1),
    L("W12", "Asking questions", "A", ["question_mark", "capital_start"],
      "Write a question that starts with a capital letter and ends with a question mark.",
      "Where is my red pencil.", "Where is my red pencil?",
      "A question asks for an answer. The question mark (?) tells the reader to read it as a question.",
      ["Write a question you could ask a new friend.", "Write a question about an animal you like."],
      ["Write a question you would like to ask a pilot."],
      ["Does your sentence ask something?", "Question words: who, what, where, why, how, can, do.", "Put a question mark at the end: ?"],
      "Can we visit Grandma after school?", grade=1),
    L("W13", "Joining with 'and'", "A", ["and_join", "end_punctuation"],
      "Join two short ideas into one sentence with the word 'and'.",
      "I have a cat. I have a fish.", "I have a cat and a fish.",
      "'And' is a joining word. It lets you put two ideas together so your writing flows.",
      ["Join these: 'I like dates. I like figs.'", "Write one sentence about two things you did today. Join them with 'and'."],
      ["Join these: 'The sun came out. We went outside.'"],
      ["Find the two ideas.", "Take away the first full stop.", "Put 'and' between the two ideas."],
      "We ate warm bread and drank mint tea.", grade=1),
    L("W14", "Describing words", "A", ["adjectives"],
      "Use two describing words (adjectives) to tell what something looks, feels or tastes like.",
      "The cat sat on the mat.", "The fluffy cat sat on the soft mat.",
      "Describing words help the reader see a picture. 'A fluffy cat' is easier to imagine than 'a cat'.",
      ["Write a sentence about your favourite toy. Use two describing words.", "Write a sentence about a fruit. What colour is it? How does it taste?"],
      ["Write a sentence about the sky today, with two describing words."],
      ["What colour is it? What size is it?", "How does it feel, sound or taste?", "Put the describing word just before the thing: a tall tree."],
      "A tall green tree grew beside our little house.", grade=1),

    # ----- Grade 2 -----
    L("W15", "More than one: plurals", "A", ["plurals"],
      "Write plurals correctly: add -s, add -es after s, x, ch or sh, and change y to -ies.",
      "I saw two cat and three box.", "I saw two cats and three boxes.",
      "A plural shows there is more than one. Most words add -s, but some words need -es or -ies so they are easy to say.",
      ["Write a sentence about animals on a farm. Say how many of each.", "Write a sentence about the things in your school bag, using numbers."],
      ["Write a sentence about fruit at the market, with at least two plurals."],
      ["Is there more than one? Then you need a plural.", "Words ending in s, x, ch or sh add -es: boxes, dishes.", "A word ending in a consonant and y changes to -ies: baby, babies."],
      "Grandpa planted five trees and filled two baskets with lemons.", grade=2),
    L("W16", "Yesterday: past tense", "A", ["past_tense"],
      "Use past tense verbs to tell about something that already happened.",
      "Yesterday I play football and I kick the ball.", "Yesterday I played football and I kicked the ball.",
      "Past tense verbs tell the reader that something is finished. Many add -ed (play, played), but some change (go, went).",
      ["Write two sentences about what you did yesterday.", "Write two sentences about a visit to your grandparents."],
      ["Write two sentences about a rainy day last week."],
      ["Did it already happen? Then use the past tense.", "Add -ed to many verbs: jump, jumped.", "Some verbs change: go, went; eat, ate; see, saw."],
      "Last Friday we visited our cousins. We played in the garden and laughed all afternoon.", grade=2),
    L("W17", "Lists with commas", "A", ["commas_in_list"],
      "Write a list of three or more things, with commas between them and 'and' before the last one.",
      "In my bag I have a pencil and a ruler and a book and an apple.",
      "In my bag I have a pencil, a ruler, a book and an apple.",
      "Commas keep the things in a list apart, so the reader does not get lost in lots of 'and's.",
      ["Write a sentence listing what you would pack for a picnic.", "Write a sentence listing four animals you might see at the zoo."],
      ["Write a sentence listing what you need to make a cake."],
      ["Count the things in your list.", "Put a comma after each thing, except the last two.", "Write 'and' before the last thing."],
      "For the picnic we packed bread, olives, cheese and grapes.", grade=2),
    L("W18", "Wow! Exclamation marks", "A", ["exclamation", "capital_start"],
      "Write a sentence that shows a strong feeling and ends with one exclamation mark.",
      "What a huge wave.", "What a huge wave!",
      "An exclamation mark (!) shows surprise, excitement or a loud voice. One is enough.",
      ["Write a sentence you might say when you see a shooting star.", "Write a sentence you might shout at a football match."],
      ["Write a sentence you might say when you open a surprise present."],
      ["Is it surprising, exciting or loud?", "Try starting with 'What a...' or 'How...'.", "End with one ! only."],
      "Look, the camel is drinking all the water!", grade=2),
    L("W19", "First, next, then", "A", ["sequence_words", "end_punctuation"],
      "Write three sentences in time order, using order words such as first, next, then and finally.",
      "I woke up. I ate breakfast. I went to school.",
      "First, I woke up. Next, I ate breakfast. Then I walked to school.",
      "Order words tell the reader when each thing happened, like signposts on a road.",
      ["Write three sentences about how you get ready for school.", "Write three sentences about how you make a sandwich."],
      ["Write three sentences about how you plant a seed."],
      ["What happened first?", "What happened next, and after that?", "Start sentences with First, Next, Then or Finally."],
      "First, we washed the olives. Next, we put them in a big jar. Finally, Grandma added salt and water.", grade=2),
    L("W20", "Check my sentences", "A", ["capital_start", "capital_names_I", "end_punctuation"],
      "Check your own sentences: a capital at the start, capitals for names and 'I', and an end mark.",
      "on monday lina and i went to madaba", "On Monday, Lina and I went to Madaba.",
      "Good writers always read their work again. Checking capitals and full stops makes your writing easy to read.",
      ["Write two sentences about your weekend, then check them.", "Write two sentences about a friend, then check them."],
      ["Write two sentences about a trip to the shops, then check them."],
      ["Point to the first letter of each sentence.", "Find names, days and the word I. Are they capitals?", "Check the end of each sentence for . ? or !"],
      "On Saturday, Yusuf and I helped Dad wash the car. We sang songs and got very wet!", grade=2),

    # ----- Grade 3 -----
    L("W21", "Joining words: because, when, if, although", "B", ["conjunction_range"],
      "Use two different joining words (because, when, if, although) to link ideas.",
      "We stayed inside. It was very hot.",
      "We stayed inside because it was very hot. When the sun went down, we played outside.",
      "Each joining word shows a different link: 'because' gives a reason, 'when' gives a time, 'if' gives a condition and 'although' shows a surprise.",
      ["Write two sentences about a hot day, using two different joining words.", "Write two sentences about a game, using 'if' and 'because'."],
      ["Write two sentences about a school trip, using two different joining words."],
      ["Which joining word gives a reason? (because)", "Which one tells us the time? (when)", "Try starting a sentence with 'Although' or 'If'."],
      "Although the hike was long, nobody complained because the view of Wadi Rum was amazing. If you go, take plenty of water.", grade=3),
    L("W22", "A recount in paragraphs", "B", ["paragraph_count", "past_tense"],
      "Write a recount of a real event in the past tense, in at least two paragraphs.",
      "We went to Jerash. We saw old columns. We had lunch. We went home.",
      "Last spring, my class visited Jerash. We walked along a long street lined with old stone columns.\n\n"
      "After lunch, our teacher showed us a huge theatre. We sang a song and heard our voices echo.",
      "A recount tells what happened, in order. A new paragraph shows the reader that the time, place or idea has changed.",
      ["Write a recount of a day out, in two paragraphs.", "Write a recount of a family celebration, in two paragraphs."],
      ["Write a recount of your last school sports day, in two paragraphs."],
      ["Paragraph 1: where did you go, and who was there?", "Start paragraph 2 when the time or place changes (After lunch, Later...).", "Keep your verbs in the past tense: went, saw, played."],
      "On Friday, we drove to the Dead Sea with my uncle. The water felt warm, and we floated like corks.\n\n"
      "Later, we covered our arms in dark mud. When we washed it off, our skin felt soft and smooth.", grade=3),
    L("W23", "Story shape: beginning, middle and end", "B", ["story_structure"],
      "Write a short story with a beginning, a middle (a problem) and an end, using signal words.",
      "There was a goat. It ate a hat.",
      "One morning, Sami took his goat to the hill. Suddenly, the goat ran off after a butterfly. "
      "Sami chased it all the way to the olive grove. In the end, he found it asleep under a tree.",
      "Stories have a shape. The beginning sets the scene, the middle brings a problem, and the end solves it.",
      ["Write a short story about a lost pet.", "Write a short story about a kite that flies away."],
      ["Write a short story about a picnic that does not go to plan."],
      ["Beginning: who, where and when? (One day...)", "Middle: what goes wrong? (Suddenly..., But then...)", "End: how is it solved? (In the end..., At last...)"],
      "Last summer, Maya and her grandfather went fishing in Aqaba. At first, the sea was calm and nothing happened. "
      "Then a big wave rocked the little boat, and Maya nearly dropped her rod. Just then, she felt a strong tug on the line. "
      "At last, she pulled up a shiny silver fish, and everyone cheered.", grade=3),

    # ----- Grade 4 -----
    L("W24", "Speech marks", "B", ["speech_marks"],
      "Put speech marks around the exact words someone says, with the punctuation inside.",
      "Mum said come and eat your dinner.", "\"Come and eat your dinner,\" said Mum.",
      "Speech marks show the reader exactly which words are spoken. The comma, ! or ? stays inside, with the spoken words.",
      ["Write two lines of a conversation between two friends at the park.", "Write what a shopkeeper and a customer say to each other."],
      ["Write two lines of a conversation between a child and a grandparent."],
      ["Which words does the person actually say?", "Put \" before and \" after those words.", "Put the comma, ! or ? before the closing speech marks."],
      "\"Look at the stars!\" whispered Hana.\n\"Which one is the brightest?\" asked her brother.", grade=4),
    L("W25", "Apostrophes", "B", ["apostrophes", "possessive_apostrophe"],
      "Use apostrophes for short forms (don't, it's) and to show belonging (Omar's ball).",
      "I cant find Omars football.", "I can't find Omar's football.",
      "In a short form, the apostrophe sits where letters are missing. With belonging, 's shows who owns something.",
      ["Write a sentence about a lost item that belongs to a friend. Use a short form too.", "Write a sentence about your brother's or sister's room, with a short form."],
      ["Write a sentence about a teacher's desk, using one short form."],
      ["Find words you squashed together: do not -> don't.", "Who owns something? Add 's: Sara's bag.", "Check: is it 'it is' (it's) or belonging (its)?"],
      "We didn't hear the baby's cry because the kettle was whistling.", grade=4),
    L("W26", "Adverbs and prepositional phrases", "B", ["adverbs", "prepositional_phrases"],
      "Add an adverb to tell how, and a prepositional phrase to tell where or when.",
      "The cat climbed.", "The cat climbed carefully onto the garden wall.",
      "Adverbs (carefully, quickly) tell how something happens. Phrases like 'onto the wall' or 'after lunch' tell where or when.",
      ["Expand: 'The boy ran.'", "Expand: 'The bird sang.'"],
      ["Expand: 'The children whispered.'"],
      ["How did it happen? Try a word ending in -ly.", "Where did it happen? Try under, beside, onto, across.", "When did it happen? Try after lunch, before sunset."],
      "Early in the morning, Huda quietly watered the plants beside the kitchen door.", grade=4),
    L("W27", "Writing instructions", "B", ["instruction_imperatives"],
      "Write at least three clear steps, each starting with a command verb.",
      "You get some bread. You put cheese on it. You eat it.",
      "1. Take two slices of bread.\n2. Spread soft cheese on one slice.\n3. Add slices of cucumber.\n4. Put the second slice on top.",
      "Instructions tell the reader exactly what to do. Starting each step with a command verb (Take, Mix, Place) keeps them short and clear.",
      ["Write instructions for making a glass of lemonade.", "Write instructions for planting a seed."],
      ["Write instructions for wrapping a present."],
      ["What do you need to do first?", "Start each step with a command verb: Take, Pour, Mix, Place.", "Number your steps or use First, Next, Finally."],
      "First, wash your hands. Next, fill a pot with soil. Then press three seeds gently into the soil. "
      "Finally, water the pot and place it on a sunny windowsill.", grade=4),

    # ----- Grade 5 -----
    L("W28", "Relative clauses", "C", ["relative_clause"],
      "Add extra information with a relative clause beginning with who, which, whose or where.",
      "My grandmother makes mansaf. She lives in Irbid.", "My grandmother, who lives in Irbid, makes the best mansaf.",
      "A relative clause tucks extra information into a sentence, so you can say more without starting a new sentence.",
      ["Combine: 'My uncle is a pilot. He flies to Cairo.'", "Combine: 'The museum has old coins. It is in Amman.'"],
      ["Combine: 'Our neighbour grows figs. Her garden is very big.'"],
      ["Use 'who' for people and 'which' for things.", "Use 'whose' for belonging and 'where' for places.", "Put commas around extra information: My aunt, who lives in Salt, ..."],
      "Petra, which was carved into pink rock, is a famous city in the south of Jordan. "
      "Visitors who walk through the narrow Siq gasp when they see the Treasury.", grade=5),
    L("W29", "Writing a letter", "C", ["letter_format"],
      "Write a letter with a greeting, a clear message of two or more sentences, and a sign-off with your name.",
      "Thank you for the book. I loved it.",
      "Dear Aunt Rania,\nThank you for the book about the stars. I have already read three chapters.\nBest wishes,\nYusuf",
      "A letter has a shape the reader expects: who it is to, the message, and who it is from.",
      ["Write a thank-you letter to a relative for a gift.", "Write a letter to a friend telling them about your holiday."],
      ["Write a letter to a cousin inviting them to visit."],
      ["Start with a greeting: Dear ..., on its own line.", "Write your message in two or more sentences.", "End with a sign-off (Best wishes, With love) and your name."],
      "Dear Grandpa,\nI hope you are well. Last week our class planted an olive tree in the school garden, and I watered it every morning. "
      "I will send you a photo when it grows taller.\nWith love,\nLina", grade=5),
    L("W30", "Formal and informal language", "C", ["formal_register"],
      "Write formally: full words instead of short forms, no chatty words, and polite phrases.",
      "Hi Mr Saleh, can't we get more books? That'd be awesome!",
      "Dear Mr Saleh, I am writing to ask whether our class could have more books in the library. I would be very grateful for your help.",
      "We change how we write for different readers. Friends get chatty language; a head teacher or a company gets formal language.",
      ["Write to the head teacher asking for a new bench in the playground.", "Write to the town council about a broken street light."],
      ["Write to a museum asking if your class can visit."],
      ["Write full words: 'cannot', not 'can't'.", "Leave out chatty words like hi, awesome and stuff.", "Try polite phrases: I am writing to..., I would be grateful if..."],
      "Dear Head Teacher, I am writing to suggest a reading corner in the playground. Pupils could read quietly in the shade during break. "
      "I would be grateful if you would consider this idea. Yours sincerely, Tala", grade=5),
    L("W31", "Persuasive writing", "C", ["persuasive"],
      "State a clear opinion and give at least two reasons, linked with words like firstly and furthermore.",
      "Trees are nice.",
      "I believe every school should plant more trees. Firstly, trees give us cool shade on hot days. Furthermore, they clean the air we breathe.",
      "Persuasive writing tries to change the reader's mind. A clear opinion and linked reasons make it convincing.",
      ["Persuade your family to walk more and drive less.", "Persuade your class to start a recycling corner."],
      ["Persuade your school to have a reading hour every week."],
      ["Say what you think: I believe..., We should...", "Give reason one with Firstly, and reason two with Furthermore or In addition.", "End by repeating your opinion strongly."],
      "In my opinion, every family should switch off lights they are not using. First, saving electricity lowers the family's bills. "
      "In addition, using less energy helps protect the planet. Finally, it is an easy habit that even young children can learn. "
      "For these reasons, let's all remember the light switch!", grade=5),

    # ----- Grade 6 -----
    L("W32", "Linking paragraphs", "C", ["paragraph_count", "paragraph_links"],
      "Write two or more paragraphs and start each new paragraph with a linking phrase.",
      "Camels are useful. They carry heavy loads. They can walk far without water.",
      "Camels are well suited to desert life. Their wide feet stop them sinking into soft sand.\n\n"
      "In addition, camels can go for many days without drinking. Their humps store fat, which gives them energy.",
      "Linking phrases at the start of a paragraph show how it connects to the one before: adding, contrasting or explaining a result.",
      ["Write two paragraphs about why reading is useful.", "Write two paragraphs about the good and bad points of screens."],
      ["Write two or three paragraphs about how your town could be greener."],
      ["Give each paragraph one main idea.", "Leave an empty line between paragraphs.", "Start new paragraphs with In addition, However, As a result or On the other hand."],
      "Olive trees grow well in Jordan's hills. Many families have a few trees near their homes.\n\n"
      "Then, in October, the harvest begins. Families spread sheets under the trees and gently shake the branches.\n\n"
      "As a result, the olives fall onto the sheets. Some are pressed for oil, and others are kept in jars to eat.", grade=6),
    L("W33", "Figurative language", "C", ["figurative"],
      "Use two kinds of figurative language: simile, metaphor or personification.",
      "The desert was hot. The wind was strong.",
      "The desert was an oven at noon, and the wind whispered across the dunes.",
      "Figurative language compares or gives human actions to things, so ordinary descriptions become surprising pictures.",
      ["Describe a thunderstorm using two kinds of figurative language.", "Describe a busy market using two kinds of figurative language."],
      ["Describe the sea at night using two kinds of figurative language."],
      ["Simile: compare with 'like' or 'as': as quiet as a cat.", "Metaphor: say it IS something else: the road was a grey ribbon.", "Personification: give it a human action: the trees whispered."],
      "The sand stretched out like a golden carpet. Above us, the stars winked one by one, and the moon was a silver lantern guarding the camp.", grade=6),
    L("W34", "Writing a report", "C", ["report_features"],
      "Write a short information report: an opening sentence, facts in the present tense, and no 'I'.",
      "I think owls are cool. I saw one once.",
      "The Arabian oryx is a desert antelope with long, straight horns. It has a white coat that reflects the sun's heat. "
      "Oryx can go a long time without drinking because they get water from plants. Today, protected herds live in a reserve in Jordan.",
      "A report gives the reader facts. Writing in the present tense, without 'I', makes it sound clear and trustworthy.",
      ["Write a short report about an animal that lives in Jordan.", "Write a short report about a fruit or vegetable."],
      ["Write a short report about a planet or the Moon."],
      ["Open with what it is: 'The ... is a ...'.", "Give three or more facts in the present tense: is, has, lives, eats.", "Leave out 'I think' and 'my'."],
      "Date palms are tall trees that grow in hot, dry places. They have long, feathery leaves at the top of a thin trunk. "
      "Their sweet fruit, called dates, grows in heavy bunches. Date palms need plenty of sunshine and water at their roots. "
      "In Jordan, many date farms are found in the Jordan Valley.", grade=6),
    L("W35", "Active and passive voice", "C", ["passive_voice"],
      "Rewrite a sentence in the passive voice, putting the thing the action happens to first.",
      "Huda baked the bread.", "The bread was baked by Huda.",
      "The passive voice moves the focus to what the action happens to. It is useful when the doer is unknown or less important.",
      ["Rewrite in the passive: 'The children painted the wall.'", "Rewrite in the passive: 'The storm damaged the old tree.'"],
      ["Rewrite in the passive: 'Our class wrote a poem.'"],
      ["Who or what does the action? Who or what receives it?", "Start with the receiver: The wall...", "Use was/were + the past form + by: was painted by..."],
      "The old fountain was repaired last year. Now it is admired by everyone who visits the square.", grade=6),
    L("W36", "Editing and proofreading", "C", ["capital_start", "end_punctuation", "apostrophes", "homophones"],
      "Proofread a piece of writing: fix capitals, end punctuation, apostrophes and sound-alike words.",
      "their going to the market tomorrow but they dont have a list",
      "They're going to the market tomorrow, but they don't have a list.",
      "Editing turns a draft into finished writing. Checking a few things one at a time is the best way to catch mistakes.",
      ["Write three sentences about a family visit, then proofread them.", "Write three sentences about a school project, then proofread them."],
      ["Write three sentences about preparing for Eid, then proofread them."],
      ["Read slowly, one sentence at a time.", "Check apostrophes: don't, can't, it's, Sara's.", "Check sound-alike words: their/there/they're, its/it's, to/too."],
      "My cousins can't wait for Eid. They're helping their grandmother bake ma'amoul, and it's going to be a busy evening.", grade=6),
]


def get(lid):
    for lesson in LESSONS:
        if lesson["id"] == lid:
            return lesson
    raise KeyError(lid)


def lessons_for_grade(grade):
    return [lesson for lesson in LESSONS if lesson.get("grade") == grade]


def _U(grade, n, strand, title, summary, refs):
    return {"id": f"WR-G{grade}-U{n:02d}", "grade": grade, "strand": strand, "title": title, "summary": summary,
            "refs": list(refs)}


# Scope and sequence (docs/CURRICULUM_CONTRACT.md): a few quick drills, then the
# writing lesson that applies them. Every lesson and every drill appears at least once.
CURRICULUM = [
    # Grade 1
    _U(1, 1, "Sentences", "My first sentences", "Write a sentence that says who does what, with a capital letter and a full stop.",
       ["drill:D002", "drill:D006", "lesson:W1", "lesson:W2"]),
    _U(1, 2, "Punctuation", "Capitals and questions", "Use capitals for names and 'I', and end questions with a question mark.",
       ["drill:D003", "drill:D004", "lesson:W11", "drill:D005", "lesson:W12"]),
    _U(1, 3, "Grammar", "Describing and joining", "Use describing words and join ideas with 'and'.",
       ["drill:D001", "drill:D008", "drill:D010", "lesson:W14", "drill:D007", "drill:D009", "lesson:W13"]),
    # Grade 2
    _U(2, 1, "Grammar", "Yesterday and more than one", "Write about the past and spell plurals correctly.",
       ["drill:D011", "drill:D012", "lesson:W16", "drill:D013", "drill:D014", "lesson:W15"]),
    _U(2, 2, "Punctuation", "Lists and exclamations", "Use commas in a list and an exclamation mark for strong feelings.",
       ["drill:D015", "lesson:W17", "drill:D016", "lesson:W18"]),
    _U(2, 3, "Grammar", "Words that fit", "Choose the right pronoun, verb form and sound-alike word.",
       ["drill:D017", "drill:D018", "drill:D019", "drill:D020"]),
    _U(2, 4, "Editing", "In order and checked", "Put sentences in time order and check your own writing.",
       ["lesson:W19", "lesson:W20"]),
    # Grade 3
    _U(3, 1, "Sentences", "Bigger, better sentences", "Add where, when and sensory details to make sentences come alive.",
       ["drill:D024", "lesson:W3", "lesson:W5"]),
    _U(3, 2, "Grammar", "Joining ideas", "Join ideas with because, but, so, when, if and although.",
       ["drill:D021", "drill:D022", "lesson:W7", "lesson:W21"]),
    _U(3, 3, "Punctuation", "Sound-alikes, speech and short forms", "Spot their, there and they're, and meet speech marks and apostrophes.",
       ["drill:D025", "drill:D026", "drill:D027", "drill:D028"]),
    _U(3, 4, "Story writing", "Recounts and stories", "Tell real and made-up events in order, with paragraphs and a clear shape.",
       ["drill:D029", "drill:D030", "lesson:W22", "drill:D023", "lesson:W23"]),
    # Grade 4
    _U(4, 1, "Sentences", "Vivid words", "Choose precise verbs, adverbs, prepositional phrases and similes.",
       ["drill:D036", "drill:D039", "lesson:W4", "lesson:W26", "lesson:W6"]),
    _U(4, 2, "Punctuation", "Speech marks", "Punctuate what characters say.",
       ["drill:D035", "drill:D038", "lesson:W24"]),
    _U(4, 3, "Punctuation", "Apostrophes", "Use apostrophes for short forms and for belonging.",
       ["drill:D031", "drill:D032", "drill:D033", "drill:D034", "lesson:W25"]),
    _U(4, 4, "Non-fiction", "Instructions", "Write clear steps with command verbs.",
       ["drill:D037", "drill:D040", "lesson:W27"]),
    # Grade 5
    _U(5, 1, "Grammar", "Relative clauses", "Add extra information with who, which, whose and where.",
       ["drill:D041", "drill:D042", "drill:D043", "drill:D044", "lesson:W28"]),
    _U(5, 2, "Sentences", "Openings and paragraphs", "Vary sentence openings and build a well-shaped paragraph.",
       ["drill:D045", "drill:D050", "lesson:W9", "lesson:W10"]),
    _U(5, 3, "Non-fiction", "Letters, formal and friendly", "Lay out a letter and choose formal or informal language.",
       ["drill:D046", "drill:D048", "lesson:W29", "lesson:W30"]),
    _U(5, 4, "Non-fiction", "Persuasive writing", "Give an opinion with linked reasons.",
       ["drill:D047", "drill:D049", "lesson:W31"]),
    # Grade 6
    _U(6, 1, "Grammar", "Active and passive", "Choose between the active and the passive voice.",
       ["drill:D051", "drill:D052", "drill:D053", "lesson:W35"]),
    _U(6, 2, "Story writing", "Vivid storytelling", "Show feelings through actions and use figurative language.",
       ["drill:D059", "lesson:W8", "lesson:W33"]),
    _U(6, 3, "Non-fiction", "Reports and linked paragraphs", "Write a factual report and link paragraphs clearly.",
       ["drill:D054", "drill:D055", "lesson:W32", "lesson:W34"]),
    _U(6, 4, "Editing", "Editing and proofreading", "Find and fix mistakes in punctuation, grammar and sound-alike words.",
       ["drill:D056", "drill:D057", "drill:D058", "drill:D060", "lesson:W36"]),
]


def _add_bank_units():
    from . import drills  # noqa: F401  (import drills first: it loads the bank without a circular-import gap)
    from .drill_bank import BANK_UNITS
    CURRICULUM.extend(BANK_UNITS)


_add_bank_units()
