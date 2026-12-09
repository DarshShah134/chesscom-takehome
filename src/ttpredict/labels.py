"""Game outcome labels, always from White's point of view."""

CLASSES = ("W", "D", "L")

# Chess.com result codes (https://www.chess.com/news/view/published-data-api, "Game results codes").
DRAW_CODES = {"agreed", "repetition", "stalemate", "insufficient", "50move", "timevsinsufficient"}
LOSS_CODES = {"checkmated", "resigned", "timeout", "lose", "abandoned", "kingofthehill", "threecheck", "bughousepartnerlose"}


def white_outcome(white_result: str, black_result: str) -> str:
    if white_result == "win" and black_result in LOSS_CODES:
        return "W"
    if black_result == "win" and white_result in LOSS_CODES:
        return "L"
    if white_result in DRAW_CODES and black_result in DRAW_CODES:
        return "D"
    raise ValueError(f"unrecognised result pair: white={white_result!r} black={black_result!r}")


def white_score(outcome: str) -> float:
    return {"W": 1.0, "D": 0.5, "L": 0.0}[outcome]
