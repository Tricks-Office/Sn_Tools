# live_bpm_monitor

Suno 등에서 재생 중인 노래를 다운로드하지 않고, Windows WASAPI 루프백으로 시스템 재생
오디오를 직접 캡처해 실시간으로 BPM을 모니터링하는 tkinter GUI 도구. 러닝용 목표 BPM
(180/90 등) 대비 오차(%)와 BPM 이력 꺾은선 그래프를 보여준다.

## 실행

```
pip install -r requirements.txt
python live_bpm_monitor.py
```

목표 BPM을 정하고 캡처 장치(기본: 시스템 기본 재생 장치)를 확인한 뒤 "감지 시작"을 누르고,
Suno 웹 플레이어 등에서 곡을 재생하면 된다. Windows 전용 도구다(WASAPI 루프백 의존).

## 문서

- [PRD](docs/PRD.md)
