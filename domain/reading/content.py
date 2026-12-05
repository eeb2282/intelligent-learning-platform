"""Original reading passages (ILP demo content).

STATUS: unreviewed original writing created for this demo. Not copied from any
publisher. Answer keys and evidence sentences were written with the passages and
are checked structurally by tests; independent adult review is still required
(Charter §11). Band labels are internal difficulty bands, NOT grade equivalents.

Sentence indices are global within a passage (0-based, in reading order).
Each band has a practice passage (feedback + retry) and a transfer passage
(independent questions on the same skills with a new text).
"""

CONTENT_VERSION = "ILP-READ-content-0.2"
STATUS = "unreviewed-original"

SKILLS = {
    "literal": "Finding details stated in the text",
    "vocabulary": "Working out word meaning from context",
    "sequence": "Putting events in order",
    "main_idea": "Identifying the main idea",
    "cause_effect": "Cause and effect",
    "inference": "Making inferences from clues",
    "transition": "Transition words and what they signal",
    "character": "Understanding characters",
    "author_purpose": "Author's purpose",
    "figurative": "Figurative language",
    "text_structure": "How the text is organised",
}


def P(pid, title, band, genre, topic, role, paragraphs, questions, glossary=()):
    return {"id": pid, "title": title, "band": band, "genre": genre, "topic": topic, "role": role,
            "paragraphs": paragraphs, "questions": questions, "glossary": glossary}


def Q(qid, skill, prompt, options, answer, evidence, explanation, need_evidence=True):
    return {"id": qid, "skill": skill, "prompt": prompt, "options": options, "answer": answer,
            "evidence": tuple(evidence), "explanation": explanation, "need_evidence": need_evidence}


PASSAGES = [
    # ------------------------------------------------------------------ Band A
    P("A1", "Pip and the Red Kite", "A", "fiction", "outdoors", "practice", [
        ["Pip had a red kite.", "She took it to the park with her dad."],
        ["The wind was strong.", "The kite flew up, up, up!", "Then the string slipped out of Pip's hand."],
        ["The kite landed in a tall tree.", "Dad found a long stick.", "He poked the kite gently until it fell down."],
        ["All the way home, Pip held the string tight."],
    ], [
        Q("A1q1", "literal", "What colour was Pip's kite?", ["Blue", "Red", "Yellow"], 1, [0],
          "The first sentence says Pip had a red kite.", need_evidence=False),
        Q("A1q2", "literal", "Where did the kite land?", ["In a tall tree", "In a pond", "On a roof"], 0, [5],
          "Paragraph 3 says the kite landed in a tall tree.", need_evidence=False),
        Q("A1q3", "cause_effect", "Why did the kite fly up high?", ["Dad threw it", "The wind was strong", "Pip ran fast"], 1, [2, 3],
          "The wind was strong, so the kite flew up.", need_evidence=False),
        Q("A1q4", "sequence", "What happened right after the string slipped?", ["Dad found a stick", "The kite landed in a tree", "Pip went home"], 1, [4, 5],
          "First the string slipped, then the kite landed in the tree.", need_evidence=False),
        Q("A1q5", "inference", "Why did Pip hold the string tight on the way home?",
          ["She did not want to lose the kite again", "The string was wet", "Dad told her to let go"], 0, [4, 8],
          "The kite flew away once, so she held on tightly to keep it safe.", need_evidence=False),
    ], glossary=(("slipped", "slid out by accident"), ("gently", "softly and carefully"))),
    P("A2", "Busy Bees", "A", "informational", "animals", "transfer", [
        ["Bees live in a home called a hive.", "Many bees live together in one hive."],
        ["Bees fly from flower to flower.", "They drink a sweet juice called nectar.", "Bees use nectar to make honey."],
        ["Bees also carry pollen from one flower to another.", "This helps flowers make seeds.", "That is why bees are so important."],
    ], [
        Q("A2q1", "vocabulary", "What is a hive?", ["A kind of flower", "A home for bees", "A sweet drink"], 1, [0],
          "The first sentence says a hive is the home where bees live.", need_evidence=False),
        Q("A2q2", "literal", "What do bees make from nectar?", ["Honey", "Seeds", "Pollen"], 0, [4],
          "Bees use nectar to make honey.", need_evidence=False),
        Q("A2q3", "cause_effect", "How do bees help flowers?", ["They water them", "They carry pollen so flowers make seeds", "They eat the leaves"], 1, [5, 6],
          "Bees carry pollen, and this helps flowers make seeds.", need_evidence=False),
        Q("A2q4", "main_idea", "What is this text mostly about?", ["How to grow flowers", "What bees do and why they matter", "How to eat honey"], 1, [7],
          "Every part tells us about bees: their home, their food and how they help flowers.", need_evidence=False),
    ], glossary=(("nectar", "a sweet juice inside flowers"), ("pollen", "a yellow powder that flowers need to make seeds"))),

    P("A3", "Where Is the Red Shoe?", "A", "fiction", "home", "practice", [
        ["Max had one red shoe.", "He looked under his bed.", "The shoe was not there."],
        ["He looked in the garden.", "His dog Bingo was lying on the grass.", "Bingo had the red shoe in his mouth!"],
        ["Max laughed and gave Bingo a hug."],
    ], [
        Q("A3q1", "literal", "Where did Max look first?", ["In the garden", "Under his bed", "In the car"], 1, [1],
          "Max looked under his bed first.", need_evidence=False),
        Q("A3q2", "literal", "Who had the red shoe?", ["Bingo the dog", "Max's sister", "A bird"], 0, [5],
          "Bingo had the red shoe in his mouth.", need_evidence=False),
        Q("A3q3", "sequence", "What did Max find in the garden?", ["A ball", "His dog with the shoe", "Nothing"], 1, [4, 5],
          "In the garden, he found Bingo with the shoe.", need_evidence=False),
        Q("A3q4", "inference", "How did Max feel at the end?", ["Happy", "Angry", "Scared"], 0, [6],
          "Max laughed and hugged Bingo, so he felt happy.", need_evidence=False),
    ], glossary=(("lying", "resting flat on something"),)),
    # ------------------------------------------------------------------ Band B
    P("B1", "The Case of the Missing Map", "B", "fiction", "mystery", "practice", [
        ["On Monday morning, Ms. Haddad unrolled the class's giant treasure map, but the corner with the X was gone.",
         "Someone had torn it off neatly, leaving a straight edge."],
        ["First, Rami checked the recycling bin.", "It held only paper cups and an empty juice box.",
         "Then Dana noticed tiny scraps of blue paper under the window.",
         "However, the map was brown, not blue, so the scraps were not a clue after all."],
        ["Meanwhile, Yusuf was studying the straight edge of the map.",
         "\"Nobody tears paper this neatly by hand,\" he said.", "\"This was cut with scissors.\""],
        ["As a result, the class checked who had borrowed scissors on Friday.",
         "Only one name was on the list: Ms. Haddad herself.",
         "She laughed and opened her drawer.",
         "Inside was the missing corner, now glued to a card that said: Well done, detectives! Your next clue is in the library."],
    ], [
        Q("B1q1", "transition", "Which word tells you Dana's discovery came AFTER Rami checked the bin?",
          ["However", "Then", "Meanwhile"], 1, [4],
          "'Then' shows the next event in time.", need_evidence=True),
        Q("B1q2", "transition", "In paragraph 2, what does 'However' signal?",
          ["A new event happens next", "The idea about the blue scraps turns out to be wrong", "Something happens at the same time"], 1, [5],
          "'However' signals a contrast: the scraps seemed like a clue, but they were the wrong colour."),
        Q("B1q3", "inference", "How did Yusuf work out that scissors were used?",
          ["He saw someone with scissors", "The edge of the map was straight and neat", "Dana told him"], 1, [1, 6, 7, 8],
          "He noticed the straight, neat edge, which is hard to make by tearing."),
        Q("B1q4", "transition", "Which transition word shows that two things were happening at the same time?",
          ["As a result", "First", "Meanwhile"], 2, [6],
          "'Meanwhile' means 'at the same time'."),
        Q("B1q5", "character", "Why did Ms. Haddad hide the corner of the map?",
          ["She wanted to give the class a puzzle to solve", "She needed it for another lesson", "She tore it by accident"], 0, [11, 12],
          "The card says 'Well done, detectives!' and gives the next clue, so it was a planned puzzle."),
    ], glossary=(("unrolled", "opened something that was rolled up"), ("scraps", "small leftover pieces"))),
    P("B2", "How a Volcano Erupts", "B", "informational", "earth science", "transfer", [
        ["Deep under the ground, it is hot enough to melt rock.", "This melted rock is called magma."],
        ["Magma is lighter than the solid rock around it.", "Because of this, it slowly rises towards the surface.",
         "It collects in a space called a magma chamber."],
        ["Gases trapped in the magma push outward, like the bubbles in a shaken bottle of fizzy drink.",
         "When the pressure becomes too great, the magma bursts through cracks in the ground.",
         "Once it reaches the surface, it is called lava."],
        ["Finally, the lava cools and hardens into new rock.", "Over many eruptions, these layers of rock can build a mountain.",
         "In other words, a volcano can grow by building itself."],
    ], [
        Q("B2q1", "vocabulary", "What is lava?", ["Magma that has reached the surface", "A kind of gas", "Rock deep underground"], 0, [7],
          "The text says that once magma reaches the surface, it is called lava."),
        Q("B2q2", "transition", "Which phrase introduces a cause?", ["Because of this", "Finally", "In other words"], 0, [3],
          "'Because of this' tells you why magma rises: it is lighter than solid rock."),
        Q("B2q3", "cause_effect", "What makes the magma burst through the ground?",
          ["The lava cools", "The pressure from trapped gases becomes too great", "Rain falls on the volcano"], 1, [5, 6],
          "Gases push outward, and when the pressure is too great the magma bursts out."),
        Q("B2q4", "sequence", "Which happens LAST?", ["Magma rises", "Lava cools into rock", "Magma collects in a chamber"], 1, [8],
          "'Finally' introduces the last step: the lava cools and hardens."),
        Q("B2q5", "transition", "What does 'In other words' tell the reader?",
          ["A new topic is starting", "The same idea is about to be said in a different way", "Something surprising will happen"], 1, [10],
          "'In other words' restates the previous idea more simply."),
    ], glossary=(("pressure", "a strong pushing force"), ("chamber", "an enclosed space"))),

    P("B3", "How Camels Survive the Desert", "B", "informational", "animals", "practice", [
        ["Camels can live in deserts where few other large animals survive.", "Their bodies have several clever features."],
        ["First, a camel's hump stores fat, not water.", "When food is scarce, the camel's body uses this fat for energy."],
        ["Second, camels can go for days without drinking.", "When they do find water, they can drink a very large amount in a short time."],
        ["In addition, long eyelashes and nostrils that can close help protect them from blowing sand.",
         "As a result, people have used camels for thousands of years to carry people and goods across deserts."],
    ], [
        Q("B3q1", "literal", "What does a camel's hump store?", ["Water", "Fat", "Sand"], 1, [2],
          "The text says the hump stores fat, not water."),
        Q("B3q2", "vocabulary", "In paragraph 2, what does 'scarce' most nearly mean?", ["Hard to find", "Delicious", "Enormous"], 0, [3],
          "When food is scarce, there isn't much of it, so the camel uses stored fat."),
        Q("B3q3", "transition", "Which transition introduces one more feature?", ["As a result", "In addition", "When"], 1, [6],
          "'In addition' adds another point to the list."),
        Q("B3q4", "cause_effect", "Because of these features, what have people done for thousands of years?",
          ["Kept camels as pets", "Used camels to carry people and goods across deserts", "Moved camels to forests"], 1, [7],
          "'As a result' links the features to how people have used camels."),
        Q("B3q5", "main_idea", "What is the main idea of the text?",
          ["Deserts are very hot", "Camels have features that help them survive in deserts", "Camels drink only once a year"], 1, [0, 1],
          "The first paragraph states it, and the others give the features."),
    ], glossary=(("scarce", "hard to find; not enough of it"), ("nostrils", "the two openings of the nose"))),
    # ------------------------------------------------------------------ Band C
    P("C1", "The Engineer Who Wrote Instructions", "C", "informational", "history", "practice", [
        ["In the twelfth century, an engineer known as al-Jazari worked for the Artuqid rulers in the city of Diyarbakır.",
         "He spent decades designing machines powered by water and weights.",
         "His most famous design was a water clock in the shape of an elephant."],
        ["What makes al-Jazari remarkable is not only what he built, but how he shared it.",
         "In 1206 he completed a book describing his machines in careful detail.",
         "Instead of simply praising his own inventions, he explained how each part was made and how the parts fitted together.",
         "He included drawings so that other craftspeople could build the devices themselves."],
        ["Not every inventor has been willing to share their methods; some kept them secret.",
         "By contrast, al-Jazari treated knowledge as something to pass on.",
         "Historians value his book because it shows how real engineering problems were solved, step by step."],
        ["Today, engineers still write instructions that others can follow.",
         "In that sense, al-Jazari's book is an ancestor of every good manual."],
    ], [
        Q("C1q1", "main_idea", "Which sentence best states the main idea of the passage?",
          ["Al-Jazari built an elephant clock.", "Al-Jazari is important because he recorded and shared how to build his machines.",
           "Many inventors kept secrets in the twelfth century."], 1, [3, 6],
          "The passage focuses on how al-Jazari shared his knowledge; the clock is one supporting detail."),
        Q("C1q2", "text_structure", "How does paragraph 3 develop the author's point?",
          ["It lists machines in time order", "It contrasts al-Jazari with inventors who kept secrets", "It describes how a water clock works"], 1, [7, 8],
          "'By contrast' signals a comparison between secrecy and al-Jazari's openness."),
        Q("C1q3", "inference", "Why did al-Jazari include drawings in his book?",
          ["To make the book more expensive", "So that other craftspeople could build the machines", "Because he could not write well"], 1, [6],
          "The text states he included drawings so others could build the devices."),
        Q("C1q4", "vocabulary", "In the last sentence, what does 'ancestor' most nearly mean here?",
          ["A relative who lived long ago", "An early example that later things grew from", "A type of machine"], 1, [10, 11],
          "Here 'ancestor' is used figuratively: an early form of today's manuals."),
        Q("C1q5", "author_purpose", "What is the author's main purpose?",
          ["To persuade readers to become engineers", "To inform readers about why al-Jazari's way of sharing knowledge mattered",
           "To tell a funny story about a clock"], 1, [3, 9],
          "The passage explains facts and why historians value al-Jazari's book."),
    ], glossary=(("remarkable", "worth noticing; unusual in a good way"), ("craftspeople", "skilled people who make things by hand"),
                 ("ancestor", "an early form from which later things developed"))),
    P("C2", "Night Shift on Tranquility Base", "C", "fiction", "space", "transfer", [
        ["The alarm did not ring so much as clear its throat.", "Amira opened one eye and checked the panel: dust storm approaching, eighteen minutes."],
        ["She had trained for this, of course.", "Still, her stomach tightened as she pulled on her suit.",
         "Outside the window, the Moon's surface lay grey and silent, a sea that had never held water."],
        ["Her task was simple: fold the solar panels before the dust could scratch them.",
         "Simple, that is, until the third panel refused to move.", "Amira did not panic.",
         "She remembered her instructor's favourite saying: when a machine stops, look for the smallest cause first."],
        ["She found it in a hinge: a single pebble, no bigger than a grain of rice.",
         "She flicked it away, and the panel folded with a sigh.",
         "With four minutes to spare, she was back inside, grinning at the storm she would now only have to watch."],
    ], [
        Q("C2q1", "figurative", "'The alarm did not ring so much as clear its throat.' What does this suggest?",
          ["The alarm was broken", "The alarm made a quiet, polite sound", "Amira was sick"], 1, [0],
          "Clearing your throat is a small sound; the author gives the alarm a human action to show how quiet it was."),
        Q("C2q2", "character", "Which detail best shows that Amira stays calm under pressure?",
          ["Her stomach tightened", "She remembered her instructor's advice and looked for the smallest cause", "She checked the panel"], 1, [7, 8],
          "Even when the panel jammed, she did not panic and followed a careful method."),
        Q("C2q3", "figurative", "Why does the author describe the surface as 'a sea that had never held water'?",
          ["To show the Moon used to have oceans", "To create a picture of a wide, flat, empty landscape", "To explain how the base gets water"], 1, [4],
          "The metaphor compares the flat grey plain to a sea while reminding us it is dry."),
        Q("C2q4", "cause_effect", "Why wouldn't the third panel move?",
          ["The storm had already arrived", "A tiny pebble was stuck in a hinge", "The battery was empty"], 1, [9],
          "Amira found a pebble the size of a grain of rice in the hinge."),
        Q("C2q5", "inference", "How does Amira feel at the end of the story?",
          ["Relieved and pleased", "Angry", "Worried about the next storm"], 0, [11],
          "She is grinning and only has to watch the storm, which shows relief and pride."),
    ], glossary=(("approaching", "coming closer"), ("hinge", "the joint that lets something open and close"))),
    P("C3", "The Rope Bridge", "C", "fiction", "community", "practice", [
        ["When the flood washed away the footbridge, the two villages on either side of the river stopped speaking to each other.",
         "Each blamed the other for not repairing it sooner."],
        ["Hala, who was twelve, thought the argument was as pointless as shouting at the rain.",
         "Every afternoon she watched her cousin Tariq across the water, waving like a lighthouse with no ship to guide."],
        ["One morning she tied a message to a stone and threw it across: 'Rope. Noon. Bring friends.'",
         "At noon, children appeared on both banks carrying every piece of rope they could find."],
        ["By evening, a narrow rope bridge swayed above the river.", "The adults, embarrassed, stopped arguing and began to help.",
         "Hala realised that sometimes the smallest voices build the strongest bridges."],
    ], [
        Q("C3q1", "vocabulary", "In paragraph 2, what does 'pointless' mean?", ["Having no useful purpose", "Very sharp", "Very loud"], 0, [2],
          "Shouting at the rain achieves nothing, so 'pointless' means useless."),
        Q("C3q2", "figurative", "'Waving like a lighthouse with no ship to guide' suggests that Tariq was...",
          ["signalling hopefully but getting no response", "working at a lighthouse", "lost at sea"], 0, [3],
          "A lighthouse with no ship keeps shining with no one to answer, just like Tariq waving across the river."),
        Q("C3q3", "character", "Which word best describes Hala?", ["Resourceful", "Lazy", "Angry"], 0, [4, 5],
          "She found a clever way to get everyone working together."),
        Q("C3q4", "cause_effect", "Why did the adults stop arguing?",
          ["The children's bridge made them feel embarrassed", "The flood came back", "Tariq told them to"], 0, [6, 7],
          "Seeing the children build a bridge made the adults embarrassed, so they joined in."),
        Q("C3q5", "inference", "What is the main message (theme) of the story?",
          ["Working together can solve problems that arguing cannot", "Rivers are dangerous", "Rope is stronger than wood"], 0, [8],
          "The last sentence states the idea: small voices working together build strong bridges."),
    ], glossary=(("pointless", "having no useful purpose"), ("embarrassed", "feeling uncomfortable because of something you did"))),
    # ------------------------------------------------------------------ added in content 0.2
    P("A4", "Lina Plants a Seed", "A", "fiction", "nature", "practice", [
        ["Lina put a small seed in a pot of soil.", "She gave it a little water every day."],
        ["For many days, nothing happened.", "Lina felt sad and wanted to give up.", "Grandma said, 'Be patient. Seeds need time.'"],
        ["One morning, Lina saw a tiny green shoot.", "It was poking out of the soil!", "Lina clapped her hands and ran to tell Grandma."],
    ], [
        Q("A4q1", "literal", "What did Lina put in the pot?", ["A seed", "A stone", "A shell"], 0, [0],
          "The first sentence says Lina put a small seed in a pot.", need_evidence=False),
        Q("A4q2", "vocabulary", "Grandma said, 'Be patient.' What does patient mean?", ["Able to wait calmly", "Very fast", "Very hungry"], 0, [4],
          "Grandma says seeds need time, so being patient means waiting calmly.", need_evidence=False),
        Q("A4q3", "sequence", "What happened after many days of nothing?", ["Lina saw a green shoot", "Lina bought a new pot", "Grandma planted a tree"], 0, [2, 5],
          "After many days, one morning Lina saw a tiny green shoot.", need_evidence=False),
        Q("A4q4", "character", "How did Lina feel when she saw the shoot?", ["Happy and excited", "Sad", "Sleepy"], 0, [7],
          "She clapped her hands and ran to tell Grandma, so she was happy and excited.", need_evidence=False),
        Q("A4q5", "inference", "What did Lina learn?", ["Some things take time", "Seeds never grow", "Water is bad for plants"], 0, [4, 5],
          "The seed did grow in the end. It just needed time, as Grandma said.", need_evidence=False),
    ], glossary=(("soil", "the earth that plants grow in"), ("shoot", "a new part of a plant that is just starting to grow"))),
    P("A5", "Sea Turtles", "A", "informational", "animals", "transfer", [
        ["Sea turtles live in warm oceans.", "They have a hard shell that keeps them safe."],
        ["A mother turtle swims to a beach to lay her eggs.", "She digs a hole in the sand with her flippers.", "Then she covers the eggs and swims back to the sea."],
        ["After about two months, the baby turtles hatch.", "They crawl across the sand to the water.", "It is a long, hard trip for such small animals."],
    ], [
        Q("A5q1", "literal", "What keeps a sea turtle safe?", ["A hard shell", "A long tail", "Sharp teeth"], 0, [1],
          "The text says turtles have a hard shell that keeps them safe.", need_evidence=False),
        Q("A5q2", "sequence", "What does the mother turtle do after she digs a hole?", ["She covers the eggs and goes back to the sea", "She eats the eggs", "She waits for the babies"], 0, [3, 4],
          "She digs a hole, then covers the eggs and swims back to the sea.", need_evidence=False),
        Q("A5q3", "vocabulary", "What does 'hatch' mean?", ["Come out of their eggs", "Fall asleep", "Swim away"], 0, [5],
          "Baby turtles hatch when they come out of their eggs.", need_evidence=False),
        Q("A5q4", "main_idea", "What is this text mostly about?", ["How sea turtles begin their lives", "How to build a sandcastle", "Why oceans are warm"], 0, [2, 5],
          "The text tells how turtle eggs are laid and how the babies reach the sea.", need_evidence=False),
    ], glossary=(("flippers", "flat legs that turtles use to swim"), ("hatch", "come out of an egg"))),

    P("B4", "Grandpa's Olive Harvest", "B", "fiction", "family", "practice", [
        ["Every November, Samir's whole family drove to Grandpa's village to pick olives.",
         "Samir usually complained about the early start, but this year was different.",
         "Grandpa had promised that Samir could help at the olive press."],
        ["First, the family spread large sheets under each tree.",
         "Next, they combed the branches with small plastic rakes, and the olives pattered down like green and purple rain.",
         "By lunchtime, Samir's arms ached and his fingers were sticky."],
        ["In the afternoon, they carried the sacks to the press.",
         "Grandpa showed Samir how to pour the olives in slowly so the press would not jam.",
         "Golden-green oil began to trickle into the jar."],
        ["Samir held the jar up to the light.",
         "'We made this,' he said proudly, and for the first time he did not mind his aching arms at all."],
    ], [
        Q("B4q1", "literal", "What did the family spread under each tree?", ["Large sheets", "Baskets", "Newspapers"], 0, [3],
          "Paragraph 2 says they spread large sheets under each tree."),
        Q("B4q2", "sequence", "Which of these happened first?", ["Spreading sheets under the trees", "Carrying sacks to the press", "Holding the jar up to the light"], 0, [3],
          "The word 'First' in paragraph 2 tells us spreading the sheets came before everything else."),
        Q("B4q3", "figurative", "The olives 'pattered down like green and purple rain'. Why compare them to rain?",
          ["They fell in many small drops", "They were wet", "It was raining that day"], 0, [4],
          "Lots of little olives falling and tapping on the sheets sound and look like raindrops."),
        Q("B4q4", "cause_effect", "Why did Grandpa tell Samir to pour the olives in slowly?",
          ["So the press would not jam", "So the oil would stay cold", "So the olives would turn purple"], 0, [7],
          "Grandpa says to pour slowly so the press would not jam."),
        Q("B4q5", "character", "How did Samir's feelings change during the story?",
          ["From complaining to feeling proud", "From proud to bored", "From happy to angry"], 0, [1, 10],
          "He usually complained, but at the end he speaks proudly about the oil they made."),
    ], glossary=(("harvest", "the time when crops are gathered"), ("trickle", "flow slowly in a thin stream"))),
    P("B5", "Why Do Leaves Change Colour?", "B", "informational", "plants", "transfer", [
        ["In many places, leaves turn from green to red, orange and yellow in autumn.", "This change is not magic; it is chemistry."],
        ["Leaves are green because they contain chlorophyll.", "Chlorophyll helps a tree use sunlight to make food.",
         "The yellow and orange colours are in the leaf all summer, but the green hides them."],
        ["When the days grow shorter and colder, the tree stops making chlorophyll.", "As the green fades, the hidden colours finally show.",
         "Some trees also make new red colours in autumn."],
        ["Eventually the leaves dry out and fall.", "This helps the tree save water through the winter."],
    ], [
        Q("B5q1", "vocabulary", "What is chlorophyll?", ["A green substance that helps leaves make food", "A kind of insect", "A cold winter wind"], 0, [2, 3],
          "Paragraph 2 says leaves are green because of chlorophyll, which helps the tree make food."),
        Q("B5q2", "cause_effect", "Why do yellow and orange colours appear in autumn?",
          ["The green fades, so the hidden colours show", "The tree paints them on", "Rain washes the leaves"], 0, [5, 6],
          "The tree stops making chlorophyll, the green fades, and the colours that were hidden can be seen."),
        Q("B5q3", "transition", "In 'the hidden colours finally show', what does 'finally' signal?",
          ["Something that happens after a wait", "Something that happens first", "A reason for something"], 0, [6],
          "'Finally' tells us the colours appear at last, after being hidden all summer."),
        Q("B5q4", "main_idea", "What is this text mostly about?", ["Why leaves change colour and fall in autumn", "How to draw a tree", "Why summer is hot"], 0, [0, 1],
          "Every paragraph explains part of the colour change and the leaves falling."),
        Q("B5q5", "inference", "Why do some trees drop their leaves before winter?", ["To save water during the cold months", "Because the leaves are too heavy", "To make more chlorophyll"], 0, [9],
          "The last sentence says dropping leaves helps the tree save water through the winter."),
    ], glossary=(("chemistry", "the science of what things are made of and how they change"), ("eventually", "in the end, after some time"))),

    P("C4", "Water in the Rose City", "C", "informational", "history", "practice", [
        ["More than two thousand years ago, the Nabataeans built a remarkable city in the desert of what is now southern Jordan.",
         "Today we call it Petra, and visitors often describe it as the Rose City because of its pink sandstone.",
         "Yet the most impressive thing about Petra may be something most tourists walk past without noticing: its water system."],
        ["Rain in the region is rare, but when it comes, it can arrive as a sudden flood.",
         "Rather than fighting this, the Nabataeans planned for it.",
         "They carved channels into the rock to guide rainwater, and they built dams to slow down dangerous floods."],
        ["The water was stored in underground cisterns, some large enough to hold water for months.",
         "Clay pipes carried water to fountains and gardens across the city.",
         "As a result, a city in the desert could support thousands of people."],
        ["The Nabataeans' achievement shows that a scarce resource can be managed with careful planning.",
         "Their methods still interest engineers who design ways to save water today."],
    ], [
        Q("C4q1", "vocabulary", "In paragraph 3, what is a cistern?", ["An underground tank for storing water", "A type of fountain", "A desert plant"], 0, [6],
          "The water was stored in underground cisterns that could hold water for months, so a cistern is a storage tank."),
        Q("C4q2", "text_structure", "How is paragraph 2 mainly organised?", ["Problem and solution", "A list of tips for tourists", "A story told in time order"], 0, [3, 4, 5],
          "It describes a problem (rare rain and sudden floods) and then the Nabataeans' solution (channels and dams)."),
        Q("C4q3", "transition", "What does 'As a result' in paragraph 3 signal?", ["An effect of what came before", "A contrasting idea", "An example"], 0, [8],
          "Because water was stored and piped, the city could support many people. 'As a result' introduces that effect."),
        Q("C4q4", "author_purpose", "Why does the author say tourists walk past the water system 'without noticing'?",
          ["To show that an important achievement is often overlooked", "To criticise tourists for walking too fast", "To explain how to find the city"], 0, [2],
          "The author wants us to see that the water system is impressive even though people rarely notice it."),
        Q("C4q5", "main_idea", "What is the main idea of the text?",
          ["The Nabataeans managed scarce water with clever engineering", "Petra is pink because of its sandstone", "Floods happen every week in Jordan"], 0, [9],
          "The final paragraph sums it up: careful planning let them manage a scarce resource."),
    ], glossary=(("scarce", "in short supply"), ("channel", "a narrow passage that guides water"))),
    P("C5", "The Silent Violin", "C", "fiction", "music", "transfer", [
        ["For three weeks, Yara's violin had stayed in its case.",
         "Ever since she had frozen on stage at the spring concert, the instrument felt less like a friend and more like a judge."],
        ["Her teacher, Mr Haddad, did not mention the concert.", "Instead, he handed her a page of music she had never seen before.",
         "'No audience,' he said. 'Just you and the notes.'"],
        ["Yara's first attempt sounded like a door creaking in the wind.", "Her second was a little smoother.",
         "By the tenth, she had stopped counting and started listening."],
        ["When she finally looked up, she noticed her little brother standing silently in the doorway, his eyes wide.",
         "Yara realised she had just played for an audience after all, and nothing terrible had happened."],
    ], [
        Q("C5q1", "figurative", "The violin felt 'more like a judge'. This suggests Yara...",
          ["felt the violin was criticising her", "wanted to become a judge", "thought the violin was broken"], 0, [1],
          "A judge decides if you did well or badly. After the concert, Yara felt her violin was judging her."),
        Q("C5q2", "inference", "Why do you think Mr Haddad did not mention the concert?",
          ["He wanted her to focus on playing, not on her fear", "He had forgotten about it", "He was angry with her"], 0, [2, 3, 4],
          "He gave her new music and said 'No audience', which takes her mind off the concert and onto the notes."),
        Q("C5q3", "figurative", "'Sounded like a door creaking in the wind' tells us her first attempt was...",
          ["rough and squeaky", "beautiful", "too quiet to hear"], 0, [5],
          "A creaking door makes a rough, squeaky sound, and her next try was 'a little smoother'."),
        Q("C5q4", "character", "How did Yara change during the story?",
          ["She went from fearful to more confident", "She went from confident to bored", "She gave up the violin"], 0, [1, 9],
          "At the start she avoided the violin; at the end she realises playing for someone went fine."),
        Q("C5q5", "inference", "What is the main message (theme) of the story?",
          ["Facing a fear in small steps can make it smaller", "Little brothers are annoying", "Concerts should be cancelled"], 0, [7, 9],
          "Practising step by step, Yara got past her fear without even noticing."),
    ], glossary=(("audience", "the people watching or listening to a performance"), ("attempt", "a try"))),
]


def sentences(passage):
    out = []
    for para_index, para in enumerate(passage["paragraphs"]):
        for s in para:
            out.append((para_index, s))
    return out


def get(pid):
    for p in PASSAGES:
        if p["id"] == pid:
            return p
    raise KeyError(pid)


def question(pid, qid):
    for q in get(pid)["questions"]:
        if q["id"] == qid:
            return q
    raise KeyError(qid)
