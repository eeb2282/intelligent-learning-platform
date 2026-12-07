"""Writing-level estimator: formulas, syllables, measures, profile and calibration on an original reference set.

The 24 reference passages below were written for this test at intended levels (four per band, several topics
and genres). They are original illustrative texts, NOT authentic student samples and NOT independently
scored; the calibration only shows that the estimator orders them sensibly.
"""
import json
import unittest

import domain  # noqa: F401
from domain.writing import level as L

# (intended band index: 0 = Grade 3–4 … 5 = College, topic, text)
REFERENCE = [
    # ---- Grade 3–4 ------------------------------------------------------------------------------------------
    (0, "beach day", """Last summer we went to the beach. It was very hot. My brother and me made a big sand castle. Then a wave came and it broke the castle. My brother was sad. I was sad to. Then we went in the water. The water was cold but it was fun. We saw a crab. The crab was small and red. My dad took a picture of it. Then we ate sandwiches and chips. I had a juice. After that we played with the ball. Then it was time to go home. I was tired in the car. I fell asleep. It was the best day ever. I want to go again next summer."""),
    (0, "my dog", """My dog is called Max. He is brown and white. He has big ears and a long tail. Max likes to play with his ball. He runs very fast. He likes to eat his food and he likes treats. Every morning I give him food and water. Max sleeps in a bed next to my bed. Sometimes he barks at the cats. Dogs are good pets because they are friendly. They can help you when you are sad. You have to walk your dog every day. You have to give them a bath to. I love my dog Max. He is my best friend and I play with him every day after school."""),
    (0, "recess", """I think we should have more recess. Recess is fun. We can play tag and soccer. We can talk to our friends. When we have recess we are happy. When we are happy we learn better. Some kids get bored in class. They want to move. If we have more recess they can run and jump. My teacher says recess is good for you. It makes your body strong. I like recess more than math. Recess should be longer. It should be one hour. That is my opinion. I hope the principal reads this and gives us more recess. Then everyone will be happy and the school will be the best school."""),
    (0, "birthday", """on my birthday i had a party. my friends came to my house. We had cake it was chocolate. Then we played games and we played musical chairs and i won. My mom gave me a present it was a bike. The bike is blue. I rode the bike in the street. My friend Sam rode it to. Then we ate pizza. Pizza is my favorite food. Then my friends went home. I said thank you to my mom. It was a good birthday. I liked my bike the most. Next year I want a party at the park so we can play more games and have more fun with everyone."""),
    # ---- Grade 5–6 ------------------------------------------------------------------------------------------
    (1, "volcanoes", """Volcanoes are one of the most powerful things in nature. A volcano is an opening in the Earth's crust where hot melted rock comes out. This melted rock is called magma when it is underground and lava when it flows out.

There are different kinds of volcanoes. Some are tall and shaped like cones, and others are wide and flat. When a volcano erupts, it can send ash high into the sky. The ash can make it hard for people to breathe, so people who live nearby sometimes have to leave their homes.

Even though volcanoes are dangerous, they are also helpful. The soil near them is very rich, which is why farmers like to grow crops there. Scientists study volcanoes so they can warn people before an eruption happens."""),
    (1, "lost at the market", """The market was so crowded that I could barely see my mom. I was looking at a stall full of shiny bracelets, and when I turned around, she was gone. My heart started pounding. I called her name, but the noise of the sellers shouting was too loud.

First, I tried to remember what my mom told me to do if I ever got lost. She said to stay in one place and find a grown-up who works there. So I walked up to the woman selling spices and told her what happened. She smiled and let me sit on a wooden stool next to her stall.

After about ten minutes, I heard a familiar voice. My mom was running toward me with a worried face. She hugged me so tight that I almost dropped my bracelet. I learned that staying calm is the best thing to do when you are scared."""),
    (1, "school uniforms", """I believe that students should wear school uniforms. There are three main reasons why uniforms are a good idea.

First, uniforms save time in the morning. When you have a uniform, you do not have to decide what to wear, so you can get ready faster and be on time for school.

Second, uniforms help students feel equal. Some families cannot buy expensive clothes, and kids sometimes tease each other about what they wear. If everyone wears the same thing, nobody gets left out.

Finally, uniforms help students focus on learning. Fashion can be distracting, but uniforms keep the attention on schoolwork.

Some people say uniforms are boring. However, students can still show their personality with their shoes or backpacks. In conclusion, uniforms make school better for everyone."""),
    (1, "recycling", """Recycling is important because it helps the planet in many ways. When we recycle paper, fewer trees need to be cut down. When we recycle plastic bottles, they can be made into new things like jackets or benches instead of sitting in a landfill for hundreds of years.

At my school, we have three bins in every classroom. The blue bin is for paper, the green bin is for plastic, and the gray bin is for trash. At first, many students put everything in the wrong bin. Then our class made posters to explain what goes where, and now almost everyone uses them correctly.

I think every family should recycle at home too. It only takes a few minutes each day, and it makes a big difference for animals and people."""),
    # ---- Grade 7–8 ------------------------------------------------------------------------------------------
    (2, "homework", """Many students complain that they have too much homework, and I think they have a point. While homework can help students practise what they learned in class, too much of it can actually harm learning.

One problem is that heavy homework loads leave students with little time for sleep. According to many doctors, teenagers need about nine hours of sleep each night, but students who spend three hours on assignments often go to bed late. When they are tired, they cannot concentrate the next day, which defeats the purpose of the homework in the first place.

Another problem is that homework takes away time from other activities that are also valuable. For example, sports, music and time with family teach skills such as teamwork and responsibility.

However, homework should not be eliminated completely. Short, focused assignments that review key ideas can be useful. Teachers should therefore set a reasonable limit, so that homework supports learning instead of replacing everything else."""),
    (2, "on stage", """When the curtain opened, the bright lights hit my face, and for a moment I forgot every word of my lines. The auditorium was silent. I could see my parents in the third row, my dad holding up his phone to record.

I had practised for weeks. Every evening after dinner, I stood in front of the mirror in my room and repeated my part until my little sister begged me to stop. Now, standing in the middle of the stage, all of that practice seemed useless.

Then I noticed my friend Lina waiting in the wings. She mouthed the first word of my line and gave me a thumbs-up. Suddenly the words came back, one after another, as if someone had unlocked a door in my head. By the end of the scene, the audience was laughing in all the right places.

That night I realised that being nervous is not the same as being unprepared."""),
    (2, "honeybees", """Honeybees are essential to the food we eat, although most people only think of them as insects that sting. About one third of the crops that humans grow depend on pollinators such as bees, including apples, almonds and cucumbers.

A honeybee colony is organised in a surprising way. Each hive has a single queen, whose main job is to lay eggs, while thousands of female worker bees collect nectar, clean the hive and protect it from intruders. The male bees, called drones, have only one purpose, which is to mate with a queen.

In recent years, the number of honeybees has declined in many countries. Scientists believe that pesticides, disease and the loss of wild flowers are responsible. As a result, some farmers now plant strips of flowers beside their fields, and some cities have begun to keep hives on rooftops. Protecting bees is not only good for nature; it also protects our food supply."""),
    (2, "libraries", """Some people say that libraries are no longer necessary because everything can be found on the internet. In my opinion, this idea is mistaken, and libraries are still one of the most valuable places in any community.

First of all, not everyone has a computer or a fast internet connection at home. Public libraries give these people free access to books, computers and printers, which they might need for school or for finding a job.

In addition, librarians can help people find information that is reliable. The internet is full of articles that are outdated or simply wrong, and it is not always easy to tell the difference. A librarian can show students how to check their sources.

Finally, libraries are quiet places where people can study, read and learn together. For these reasons, cities should continue to fund their libraries rather than closing them."""),
    # ---- Grade 9–10 -----------------------------------------------------------------------------------------
    (3, "bicycle lanes", """Cities that invest in protected bicycle lanes are not simply catering to a small group of enthusiasts; they are making a practical decision about health, traffic and the environment. Although critics argue that bike lanes take space away from cars, the evidence from cities such as Copenhagen and Seville suggests that the benefits significantly outweigh the costs.

The most obvious advantage is reduced congestion. When cycling becomes safe and convenient, a considerable number of short trips shift from cars to bicycles, which frees road space for buses, deliveries and emergency vehicles. In Seville, for instance, the number of daily bicycle trips increased roughly tenfold within a few years of building a connected network.

Bike lanes also improve public health. Regular cycling lowers the risk of heart disease, and fewer cars mean cleaner air for everyone, including people who never ride a bike.

Admittedly, building these lanes requires money and careful planning, and some businesses initially fear losing customers who arrive by car. However, studies of shopping streets have found that cyclists tend to visit more often and spend comparable amounts. Cities that hesitate, therefore, risk falling behind."""),
    (3, "desert night", """The wind dropped just after sunset, and the desert, which had roared all afternoon, became so quiet that I could hear the sand settling around our tent. My grandfather, a man who had crossed this valley on foot as a boy, sat beside the fire without speaking, turning a small glass of tea in his hands.

I asked him whether he had ever been afraid out here. He considered the question for so long that I assumed he had not heard it. Then, pointing at the sky, he told me about the night his camel wandered off and he had to navigate home using only the stars.

"Fear is useful," he said, "as long as it does not do the steering."

Lying awake later, staring at the thick band of the Milky Way, I tried to imagine him at my age: alone, cold, and trusting a map that no one had drawn. For the first time, the stars did not look decorative. They looked like directions."""),
    (3, "water scarcity", """Water scarcity is one of the most serious challenges facing countries in dry regions, and its causes are more complex than a simple lack of rain. Rapid population growth, inefficient irrigation and ageing pipes that leak a significant proportion of the supply all contribute to the problem.

Agriculture is a particularly important factor. In many arid countries, farming consumes more than half of all fresh water, yet traditional flood irrigation allows much of it to evaporate before it reaches the roots of the plants. Drip irrigation, which delivers small amounts of water directly to each plant, can reduce this waste considerably, although the equipment is expensive for small farmers.

Some governments have responded by investing in desalination plants, which remove salt from sea water. This approach provides a reliable supply, but it consumes large amounts of energy and produces salty waste that can damage marine life. Consequently, most experts argue that no single solution will be sufficient; instead, countries need a combination of conservation, repair and new technology."""),
    (3, "learning from failure", """Failure is often treated as something to hide, but I have come to believe that it is one of the most effective teachers a person can have. This belief did not come from a book; it came from losing a chess tournament I had expected to win.

In the final round, I reached a position that was clearly winning, and instead of calculating carefully, I played quickly, assuming my opponent would resign. Three moves later, I had blundered my queen. Walking home, I replayed the game in my head and felt embarrassed rather than curious.

A week later, however, my coach asked me to analyse the game with him. As we examined each move, I realised that my mistake was not a lack of knowledge but a lack of discipline. That insight changed the way I approach every game: I now check for my opponent's threats before every move, even when the position seems simple.

Success would have confirmed my habits. Failure, by contrast, forced me to examine them."""),
    # ---- Grade 11–12 ----------------------------------------------------------------------------------------
    (4, "social media", """It has become fashionable to blame social media for nearly every weakness of modern democracy, from polarisation to the spread of conspiracy theories. The criticism is not unfounded, yet it risks obscuring a more uncomfortable truth: the platforms largely amplify tendencies that already exist in their users.

Consider the phenomenon of the echo chamber. Algorithms certainly reward content that provokes strong reactions, and outrage, as any newspaper editor could confirm, has always attracted readers. What social media changes is not the human appetite for confirmation but the speed and scale at which that appetite can be satisfied. A rumour that once circulated among neighbours can now reach millions before anyone has checked whether it is true.

Recognising this distinction matters because it shapes the remedies we pursue. If the problem were purely technological, regulation of algorithms would be sufficient. Since it is also cultural, any lasting solution must include education that teaches citizens to evaluate sources, tolerate disagreement and resist the comfortable certainty of their own side. Regulation can slow the current; only habits of mind can change its direction."""),
    (4, "grandmother's kitchen", """My grandmother's kitchen was never quiet, even when no one was speaking. The refrigerator hummed in a low, uneven rhythm; the radio, permanently tuned to a station that played songs older than my parents, murmured from the windowsill; and somewhere beneath it all, a pot of lentils simmered with the patience of someone who had nowhere else to be.

As a child, I treated that kitchen as background, the place where meals appeared rather than the place where they were made. Only after she moved into my aunt's apartment, leaving the house empty and its cupboards bare, did I understand how much of her life had been stored there: in the dented saucepan she refused to replace, in the handwritten recipes whose measurements were mostly gestures, in the chipped tile she had stopped noticing decades ago.

I visited the house once before it was sold. Without the noise, the room seemed smaller, almost apologetic. I stood by the stove for a long time, waiting, absurdly, for the radio to come on."""),
    (4, "printing press", """The printing press is frequently described as the invention that made the modern world, a claim that is broadly accurate but easily oversimplified. Gutenberg's movable type did not, by itself, produce mass literacy, religious reform or the scientific revolution; rather, it altered the conditions under which those transformations became possible.

Before printing, the reproduction of texts depended on scribes, whose labour was slow, expensive and prone to error. Each copy of a manuscript could introduce new mistakes, so scholars in different cities might be reading subtly different versions of the same work. Printing standardised texts, allowing readers separated by hundreds of miles to refer to identical pages, which in turn made sustained scholarly debate far more practical.

Nevertheless, the consequences unfolded gradually. Literacy rates in much of Europe remained low for generations, and the earliest printed books were costly objects owned largely by the wealthy and by institutions. The press therefore functioned less as a sudden revolution than as an accelerant, intensifying changes in education, commerce and religion that were already under way."""),
    (4, "zoos", """Few institutions provoke such divided reactions as the modern zoo. To some visitors it is a place of wonder and education; to its critics it is a prison with a gift shop. Both descriptions contain an element of truth, which is precisely why the debate deserves more careful thought than slogans allow.

The strongest argument against zoos concerns the welfare of large, wide-ranging animals. Elephants and polar bears, for example, travel enormous distances in the wild, and even the most generous enclosure cannot replicate that freedom. Repetitive behaviours such as pacing, which are common among these species in captivity, suggest genuine distress rather than mere boredom.

Yet dismissing zoos entirely ignores their role in conservation. Several species, including the Arabian oryx, survived only because captive breeding programmes preserved them until they could be reintroduced into protected habitats. The more defensible position, then, is neither abolition nor uncritical support but reform: zoos should concentrate on species that genuinely benefit from captive care, and they should phase out the display of animals whose needs they cannot meet."""),
    # ---- College --------------------------------------------------------------------------------------------
    (5, "language acquisition", """Research on second-language acquisition has increasingly challenged the assumption that explicit grammar instruction is either necessary or sufficient for fluency. Although early studies suggested that learners who memorised rules performed better on written tests, subsequent work has demonstrated that such knowledge does not reliably transfer to spontaneous speech, where processing constraints limit the learner's capacity to consult declarative rules in real time.

This distinction between explicit and implicit knowledge has significant pedagogical implications. If communicative competence depends primarily on implicit representations, which develop through extensive exposure to meaningful input, then classroom time devoted to decontextualised drills may yield diminishing returns. Nevertheless, it would be premature to conclude that explicit instruction is irrelevant. A substantial body of evidence indicates that focused attention to form, when integrated within communicative tasks, can accelerate the noticing of features that learners might otherwise overlook.

The more defensible position, therefore, is not a choice between explicit and implicit approaches but an account of how they interact. Explicit knowledge appears to function less as a direct source of fluent production than as a scaffold that directs attention, thereby shaping the input from which implicit knowledge is eventually constructed."""),
    (5, "urban heat islands", """The urban heat island effect, whereby metropolitan areas experience significantly higher temperatures than their rural surroundings, is often attributed simply to the prevalence of concrete and asphalt. This explanation, while accurate as far as it goes, understates the extent to which the phenomenon emerges from the interaction of several distinct mechanisms, including reduced evapotranspiration, the geometry of street canyons and the concentration of waste heat from vehicles and air conditioning.

Disentangling these factors matters because interventions differ considerably in cost and effectiveness. Reflective roofing, for instance, reduces the absorption of solar radiation but has a limited effect on night-time temperatures, which are governed largely by the slow release of heat stored in dense building materials. Urban vegetation, by contrast, offers both shading and evaporative cooling, although its benefits depend on adequate irrigation, a constraint that is particularly acute in arid cities.

Consequently, policies that treat the heat island as a single problem with a single solution are likely to disappoint. A more promising approach integrates multiple strategies, calibrated to local climate and urban form, and evaluates their combined effect over complete daily and seasonal cycles rather than isolated afternoon measurements."""),
    (5, "memory and identity", """It is tempting to regard memory as a kind of archive, a faithful record from which the past can be retrieved more or less intact. Yet decades of psychological research suggest a more unsettling picture: each act of remembering is also an act of reconstruction, in which fragments of experience are reassembled under the influence of present beliefs, emotions and expectations.

This finding complicates the intuitive view that personal identity rests on continuity of memory. If the memories that anchor our sense of self are continually revised, then the self they sustain is less a stable foundation than an ongoing narrative, one that is perpetually edited to remain coherent with who we currently believe ourselves to be. The implication is not that identity is illusory, but that it is constituted partly through interpretation rather than simply discovered.

Such a conclusion carries ethical as well as theoretical weight. Legal systems, for instance, frequently treat confident eyewitness testimony as compelling evidence, despite substantial evidence that confidence and accuracy are only weakly correlated. Acknowledging the reconstructive nature of memory therefore demands not scepticism toward all recollection, but a more cautious and contextual assessment of its reliability."""),
    (5, "a novel's ending", """Critics have often read the novel's ending as a conventional reconciliation, in which the estranged siblings, having survived their father's death and the loss of the family farm, finally recognise their mutual dependence. Such a reading, however, overlooks the deliberate ambiguity of the final chapter, where reconciliation is gestured toward but never fully enacted.

The narrator's language is revealing in this respect. Throughout the novel, the farm is described in terms of inheritance and obligation, yet in the closing pages these terms disappear, replaced by a vocabulary of distance and weather that resists any settled meaning. When the elder sister finally returns, the reunion is conveyed almost entirely through gesture: a hand placed on a gate, a door left unlocked. Whether these gestures signify forgiveness or merely exhaustion remains deliberately unresolved.

This restraint is not an evasion but a formal argument. By refusing the consolations of a tidy resolution, the novel suggests that family bonds, once fractured, are not restored so much as renegotiated, provisionally and without guarantees. The ending's ambiguity thus becomes its most honest feature, mirroring the uncertain terms on which the siblings must continue to live with one another."""),
]

RUN_ONS = (" And then we went to the shop and we bought ice cream and it was cold and it was so good and my brother "
           "dropped his ice cream and he cried and my dad bought him another one and then we went to the car and we "
           "drove home and it was a long drive. Then we got home and we had a bath and we had dinner and we watched "
           "TV and my mom said it was bedtime and we went to bed and I was so tired and I slept and I dreamed about "
           "the beach and the crab and the sand castle and the waves. And the next day we told our friends about the "
           "beach and they said it was cool and they want to go to the beach too and we said we can all go together "
           "next summer and it will be the best day ever and we will make the biggest sand castle in the world.")


def spearman(xs, ys):
    def ranks(v):
        order = sorted(range(len(v)), key=lambda i: v[i])
        r = [0.0] * len(v)
        i = 0
        while i < len(v):
            j = i
            while j + 1 < len(v) and v[order[j + 1]] == v[order[i]]:
                j += 1
            for k in range(i, j + 1):
                r[order[k]] = (i + j) / 2 + 1
            i = j + 1
        return r
    rx, ry = ranks(xs), ranks(ys)
    mx, my = sum(rx) / len(rx), sum(ry) / len(ry)
    cov = sum((a - mx) * (b - my) for a, b in zip(rx, ry))
    sx = sum((a - mx) ** 2 for a in rx) ** 0.5
    sy = sum((b - my) ** 2 for b in ry) ** 0.5
    return cov / (sx * sy)


class Formulas(unittest.TestCase):
    def test_published_constants(self):
        self.assertAlmostEqual(L.flesch_reading_ease(100, 5, 150), 206.835 - 1.015 * 20 - 84.6 * 1.5)
        self.assertAlmostEqual(L.flesch_kincaid_grade(100, 5, 150), 0.39 * 20 + 11.8 * 1.5 - 15.59)
        self.assertAlmostEqual(L.coleman_liau(100, 5, 450), 0.0588 * 450 - 0.296 * 5 - 15.8)
        self.assertAlmostEqual(L.automated_readability_index(100, 5, 450), 4.71 * 4.5 + 0.5 * 20 - 21.43)
        self.assertAlmostEqual(L.smog(30, 30), 1.0430 * 30 ** 0.5 + 3.1291)

    def test_counts_on_a_hand_checked_text(self):
        r = L.readability("The cat sat on the mat. The dog ran to the big red barn.")
        self.assertEqual((r["words"], r["sentences"], r["syllables"], r["letters"]), (14, 2, 14, 41))
        self.assertAlmostEqual(r["flesch_reading_ease"], round(206.835 - 1.015 * 7 - 84.6, 1))
        self.assertAlmostEqual(r["flesch_kincaid_grade"], round(0.39 * 7 + 11.8 - 15.59, 1))
        self.assertIsNone(r["smog"])
        self.assertIn("needs more text", r["smog_note"])

    def test_smog_only_with_30_sentences(self):
        r = L.readability(" ".join(["Analysis of evidence is necessary."] * 31))
        self.assertIsNotNone(r["smog"])
        self.assertAlmostEqual(r["smog"], round(L.smog(31, 31 * 3), 1))

    def test_bands(self):
        self.assertEqual(L.grade_band_label(6.2), "about Grade 6")
        self.assertEqual(L.grade_band_label(9.6), "Grades 9–10")
        self.assertEqual(L.grade_band_label(11.6), "Grades 11–12")
        self.assertEqual(L.grade_band_label(14), "college")
        self.assertEqual(L.grade_band_label(1.2), "Grade 2 or below")


class Syllables(unittest.TestCase):
    WORDS = {
        # one syllable
        "the": 1, "cat": 1, "make": 1, "makes": 1, "jumped": 1, "called": 1, "played": 1, "smile": 1, "whole": 1,
        "there": 1, "were": 1, "are": 1, "eye": 1, "you": 1, "school": 1, "through": 1, "thought": 1, "queue": 1,
        "true": 1, "blue": 1, "league": 1, "cheese": 1, "goes": 1, "lies": 1, "times": 1, "breathe": 1, "fire": 1,
        "strength": 1, "curled": 1, "watched": 1, "hour": 1,
        # two
        "table": 2, "little": 2, "apple": 2, "people": 2, "wanted": 2, "needed": 2, "boxes": 2, "watches": 2,
        "places": 2, "pages": 2, "happy": 2, "going": 2, "seeing": 2, "flying": 2, "playing": 2, "player": 2,
        "beyond": 2, "lion": 2, "quiet": 2, "lovely": 2, "careful": 2, "statement": 2, "movement": 2, "value": 2,
        "rescue": 2, "unique": 2, "region": 2, "special": 2, "nation": 2, "science": 2, "tumbled": 2, "centre": 2,
        "tables": 2, "studied": 2, "cities": 2, "river": 2, "garden": 2, "flower": 2, "yellow": 2, "goodbye": 2,
        "species": 2, "dinner": 2, "puzzled": 2, "riot": 2, "fluent": 2, "cruel": 2, "doing": 2, "create": 2,
        # three
        "beautiful": 3, "different": 3, "family": 3, "idea": 3, "area": 3, "video": 3, "radio": 3, "curious": 3,
        "various": 3, "obvious": 3, "religious": 3, "delicious": 3, "piano": 3, "media": 3, "happier": 3,
        "carefully": 3, "violin": 3, "champion": 3, "created": 3, "dangerous": 3, "important": 3, "tomorrow": 3,
        "visual": 3, "society": 4, "enthusiasm": 5, "completely": 3, "realise": 3, "museum": 3, "recipe": 3,
        "easiest": 3, "opinion": 3, "million": 2, "brilliant": 2, "anxious": 2, "gorgeous": 2,
        # four and more
        "interesting": 4, "january": 4, "actually": 4, "situation": 4, "experience": 4, "comfortable": 4,
        "individual": 5, "university": 5, "organisation": 5, "communication": 5, "continuous": 4,
        "spontaneous": 4, "consequently": 4, "significant": 4, "perspective": 3, "analyse": 3, "environment": 4,
        "evaporate": 4, "irrigation": 4, "tourism": 3, "librarian": 4, "comedian": 4, "medium": 3,
    }

    def test_word_list(self):
        wrong = {w: (L.syllables(w), n) for w, n in self.WORDS.items() if L.syllables(w) != n}
        self.assertEqual(wrong, {}, "syllable counter disagrees (got, expected)")

    def test_hyphens_digits_and_contractions(self):
        self.assertEqual(L.syllables("well-known"), 2)
        self.assertEqual(L.syllables("don't"), 1)
        self.assertEqual(L.syllables("they're"), 1)
        self.assertEqual(L.syllables("2024"), 4)
        self.assertEqual(L.syllables(""), 0)


class Measures(unittest.TestCase):
    def test_mtld_known_behaviour(self):
        self.assertEqual(L.mtld([]), 0.0)
        self.assertGreater(L.mtld("the quick brown fox jumps over a lazy dog near our river bank".split() * 3),
                           L.mtld("the dog the dog the dog the dog the dog the dog".split() * 3))
        # robust to length: doubling a varied text does not double MTLD
        text = REFERENCE[13][2]
        once = L.mtld(L._lw(text))
        self.assertLess(abs(L.mtld(L._lw(text + " " + text)) - once) / once, 0.35)

    def test_academic_list_size_and_families(self):
        self.assertGreaterEqual(len(L.ACADEMIC_LIST), 550)
        self.assertLessEqual(len(L.ACADEMIC_LIST), 800)
        for w in ("analyse", "analysed", "consequently", "significant", "perspectives", "evaluating"):
            self.assertIn(w, L.ACADEMIC_FORMS, w)
        for w in ("important", "different", "dog", "went"):
            self.assertNotIn(w, L.ACADEMIC_FORMS, w)

    def test_clause_analysis_splits_run_ons_into_main_clauses(self):
        c = L._clause_profile("We went to the park and we played and then we ate and it was fun.")
        self.assertGreaterEqual(c["tunits"], 4)
        c = L._clause_profile("Although the storm had passed, the fishermen, who were exhausted, stayed home.")
        self.assertEqual(c["tunits"], 1)
        self.assertGreaterEqual(c["subs"], 2)
        c = L._clause_profile("Sara and I went to the market.")
        self.assertEqual(c["tunits"], 1)
        c = L._clause_profile("Turning the corner, she saw the sea.")
        self.assertGreaterEqual(c["reduced"], 1)

    def test_measures_are_json(self):
        json.dumps(L.estimate(REFERENCE[9][2]))


class Profile(unittest.TestCase):
    def setUp(self):
        self.results = [(band, topic, L.estimate(text)) for band, topic, text in REFERENCE]

    def test_reference_passages_are_long_enough_and_distinct_topics(self):
        for band, topic, text in REFERENCE:
            self.assertGreaterEqual(len(L._lw(text)), 100, topic)
        self.assertEqual(len({t for _, t, _ in REFERENCE}), len(REFERENCE))
        self.assertEqual(sorted({b for b, _, _ in REFERENCE}), [0, 1, 2, 3, 4, 5])

    def test_spearman_with_intended_level(self):
        rho = spearman([b for b, _, _ in self.results], [r["overall"]["score"] for _, _, r in self.results])
        self.assertGreaterEqual(rho, 0.85, f"Spearman rho {rho:.3f}")

    def test_band_means_increase(self):
        means = []
        for b in range(6):
            xs = [r["overall"]["score"] for band, _, r in self.results if band == b]
            means.append(sum(xs) / len(xs))
        self.assertEqual(means, sorted(means), means)

    def test_mostly_within_one_band(self):
        off = [(topic, band, r["overall"]["band"]) for band, topic, r in self.results if abs(r["overall"]["band"] - band) > 1]
        self.assertLessEqual(len(off), 2, off)

    def test_six_traits_with_descriptors_and_move_up(self):
        r = self.results[8][2]
        self.assertEqual([t["key"] for t in r["traits"]], [k for k, _ in L.TRAITS])
        for t in r["traits"]:
            self.assertIn(t["level"], L.BANDS)
            self.assertTrue(t["descriptor"])
            self.assertTrue(t["move_up"])
            self.assertEqual(len(t["cells"]), 6)
            self.assertEqual(sum(c["state"] == "current" for c in t["cells"]), 1)
        self.assertEqual(r["label"], "Estimate, not a test result")
        self.assertEqual(r["readability"]["label"], "Text complexity")

    def test_overall_is_capped_by_conventions_or_organisation(self):
        for _, topic, r in self.results:
            s = {t["key"]: t["score"] for t in r["traits"]}
            self.assertLessEqual(r["overall"]["score"], min(s["conventions"], s["organisation"]) + 1.0 + 1e-6, topic)

    def test_padding_with_run_ons_does_not_inflate_the_level(self):
        weak = REFERENCE[0][2]
        before = L.estimate(weak)
        after = L.estimate(weak + RUN_ONS)
        self.assertGreater(after["readability"]["consensus_grade"], before["readability"]["consensus_grade"] + 2)
        self.assertLessEqual(after["overall"]["band"], 2)  # never above Grade 7–8
        self.assertLessEqual(after["overall"]["score"], before["overall"]["score"] + 0.5)

    def test_long_sentences_alone_do_not_raise_fluency(self):
        weak = REFERENCE[1][2]
        joined = weak.replace(". ", " and ").replace("and He", "and he")
        a, b = L.estimate(weak), L.estimate(joined)
        fa = next(t for t in a["traits"] if t["key"] == "fluency")["score"]
        fb = next(t for t in b["traits"] if t["key"] == "fluency")["score"]
        self.assertLessEqual(fb, fa + 0.5)
        self.assertLessEqual(b["overall"]["band"], 2)

    def test_strong_prose_under_100_words_asks_for_more(self):
        text = " ".join(REFERENCE[20][2].split()[:80])
        r = L.estimate(text)
        self.assertFalse(r["ok"])
        self.assertIn("Write more to get a level", r["message"])
        self.assertNotIn("overall", r)

    def test_deterministic(self):
        self.assertEqual(json.dumps(L.estimate(REFERENCE[14][2]), sort_keys=True),
                         json.dumps(L.estimate(REFERENCE[14][2]), sort_keys=True))


class Guidance(unittest.TestCase):
    def test_one_next_step_with_model_on_another_topic(self):
        for band, topic, text in REFERENCE[:20]:
            r = L.estimate(text)
            nx = r["next"]
            self.assertIn(nx["trait"], dict(L.TRAITS))
            if nx["model"]:
                trait_band = next(t["band"] for t in r["traits"] if t["key"] == nx["trait"])
                self.assertEqual(nx["target"], L.BANDS[trait_band + 1])
                self.assertNotIn(nx["model_topic"], set(L._lw(text)), topic)

    def test_every_trait_has_guidance_for_every_next_band(self):
        for key, _ in L.TRAITS:
            for b in range(1, 6):
                technique, how, models = L.GUIDANCE[key][b]
                self.assertTrue(technique and how)
                self.assertEqual(len(models), 2)
                self.assertNotEqual(models[0][0].split()[0], models[1][0].split()[0])

    def test_capping_trait_is_the_next_step(self):
        weak = REFERENCE[3][2]  # lower-case starts and run-ons
        r = L.estimate(weak + " " + REFERENCE[3][2])
        if r["overall"]["capped_by"]:
            self.assertEqual(r["next"]["trait_name"], r["overall"]["capped_by"])


if __name__ == "__main__":
    unittest.main()
