import sys
from pathlib import Path

# tests/ 밖의 core/, gui/ 패키지를 pytest 실행 위치와 무관하게 임포트할 수 있도록
# doc_converter 루트를 sys.path에 추가한다.
sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
