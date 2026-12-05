"""Sentence-to-paragraph writing micro-lessons (original, unreviewed demo content).

Each lesson follows the Charter §12 loop: one skill -> model -> brief explanation ->
child writes -> what works -> one next improvement -> revise -> model answer only
after a revision -> later, an unfamiliar prompt checks the skill independently.
Model sentences are original illustrative examples, not authentic student samples,
and carry no grade-level claim.
"""
CONTENT_VERSION = "ILP-WRITE-content-0.1"
STATUS = "unreviewed-original"
RUBRIC_VERSION = "ILP-WRITE-rubric-provisional-1"

CONVENTIONS = ("capital_start", "end_punctuation")


def L(lid, title, band, focus, goal, before, after, why, prompts, independent, hints, model, base=None, banned=()):
    return dict(id=lid, title=title, band=band, focus=tuple(focus), goal=goal, before=before, after=after, why=why,
                prompts=tuple(prompts), independent=tuple(independent), hints=tuple(hints), model=model,
                base=base, banned=tuple(banned))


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


def get(lid):
    for lesson in LESSONS:
        if lesson["id"] == lid:
            return lesson
    raise KeyError(lid)
