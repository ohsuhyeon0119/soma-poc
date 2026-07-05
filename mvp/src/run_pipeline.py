import argparse
import re

from config import NOVEL_PATH
from logging_config import setup_logging
from pipeline import index_texts

setup_logging()

EPISODE_START_PATTERN = re.compile(r"(?=Episode 3\. 계약 \(\d+\))")
NEXT_EPISODE_MARKER = "Episode 4."


def load_episode3_chunks() -> list[str]:
    text = NOVEL_PATH.read_text(encoding="utf-8")

    start = text.index("Episode 3. 계약 (1)")
    end = text.index(NEXT_EPISODE_MARKER, start)
    episode3_text = text[start:end]

    chunks = [c.strip() for c in EPISODE_START_PATTERN.split(episode3_text) if c.strip()]
    return chunks


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--reset", action="store_true", help="실행 전 DB를 초기화한다")
    args = parser.parse_args()

    chunks = load_episode3_chunks()
    print(f"Episode 3: {len(chunks)}개 화 발견")

    def on_progress(i, total, message):
        print(f"\n[{i}/{total}] 화 처리 중... ({message})")

    index_texts(chunks, reset=args.reset, on_progress=on_progress)
    print("\n인덱싱 완료. http://localhost:7474 에서 확인하세요.")


if __name__ == "__main__":
    main()
