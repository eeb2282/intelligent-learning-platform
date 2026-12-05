from django.urls import path

from .views import arabic, chess, core, math, reading, writing

urlpatterns = [
    path("", core.home, name="home"),
    path("progress/", core.progress, name="progress"),
    path("review/", core.review_queue, name="review"),
    path("review/math/<str:code>/<str:mode>/<int:card>/", core.review_math, name="review_math"),
    path("placement/<str:subject>/", core.placement, name="placement"),
    path("math/", math.home, name="math_home"),
    path("math/<str:code>/", math.lesson, name="math_lesson"),
    path("math/<str:code>/<str:mode>/", math.activity, name="math_activity"),
    path("reading/", reading.home, name="reading_home"),
    path("reading/<str:pid>/", reading.passage, name="reading_passage"),
    path("writing/", writing.home, name="writing_home"),
    path("writing/submission/<int:sid>/", writing.submission, name="writing_submission"),
    path("writing/<str:lid>/", writing.lesson, name="writing_lesson"),
    path("writing/<str:lid>/independent/", writing.lesson, {"mode": "independent"}, name="writing_independent"),
    path("arabic/", arabic.home, name="arabic_home"),
    path("arabic/text/<str:tid>/", arabic.text, name="arabic_text"),
    path("arabic/vocab/", arabic.vocab, name="arabic_vocab"),
    path("arabic/grammar/", arabic.grammar, name="arabic_grammar"),
    path("arabic/order/", arabic.order, name="arabic_order"),
    path("arabic/write/", arabic.write, name="arabic_write"),
    path("chess/", chess.home, name="chess_home"),
    path("chess/play/", chess.play, name="chess_play"),
    path("chess/game/", chess.save_game, name="chess_save_game"),
    path("chess/<str:kind>/<str:cid>/", chess.puzzle, name="chess_puzzle"),
    path("chess/<str:kind>/<str:cid>/check/", chess.puzzle_check, name="chess_check"),
]
