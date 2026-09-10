# TOOLS.md — Sn_Tools 전체 Tool 목록

이 저장소에 있는 모든 Tool의 목록과 현황을 관리한다(CLAUDE.md 5장). 새 Tool을
추가하거나 상태가 바뀔 때 이 표를 함께 갱신한다.

| Tool명 | 설명 | 상태 | 경로 | 문서 |
|---|---|---|---|---|
| bpm_corrector_gui | 오디오 파일의 BPM을 감지하고 목표 BPM으로 타임스트레칭하여 MP3로 저장하는 GUI 도구 (메타데이터 보존) | 완료 | [tools/bpm_corrector_gui](tools/bpm_corrector_gui) | [PRD](tools/bpm_corrector_gui/docs/PRD.md) |
| batch_bpm_detector | 폴더 내 모든 MP3 파일의 BPM을 일괄 감지해 화면 표시·CSV 저장하는 GUI 도구 | 완료 | [tools/batch_bpm_detector](tools/batch_bpm_detector) | [PRD](tools/batch_bpm_detector/docs/PRD.md) |
| live_bpm_monitor | 시스템 재생 오디오를 WASAPI 루프백으로 캡처해 실시간 BPM을 모니터링하는 GUI 도구 | 완료 | [tools/live_bpm_monitor](tools/live_bpm_monitor) | [PRD](tools/live_bpm_monitor/docs/PRD.md) |
| md_to_docx | 마크다운(.md) 파일을 한글 폰트가 적용된 워드(.docx) 문서로 변환하는 CLI 스크립트 | 완료 | [tools/md_to_docx](tools/md_to_docx) | [PRD](tools/md_to_docx/docs/PRD.md) |
| epub_to_md | EPUB 전자책의 텍스트 내용만 추출해 Markdown으로 변환하는 GUI 도구 | 완료 | [tools/epub_to_md](tools/epub_to_md) | [PRD](tools/epub_to_md/docs/PRD.md) |
| subtitle_tool | MP4 음성 추출, Whisper 기반 SRT 생성, SRT→TXT 변환, Claude 기반 자막 교정을 제공하는 통합 GUI 도구 | 완료 | [tools/subtitle_tool](tools/subtitle_tool) | [PRD](tools/subtitle_tool/docs/PRD.md) |
| doc_converter | PDF/DOCX/Markdown 파일을 GUI에서 상호 변환하는 도구 (제목·목록·표 서식 유지, 이미지 제외) | 완료 (Phase 0~3 전체 구현·코드 리뷰 승인. 4방향 변환 전체 동작) | [tools/doc_converter](tools/doc_converter) | [PRD](tools/doc_converter/docs/PRD.md) · [SRS](tools/doc_converter/docs/SRS.md) · [Implementation Plan](tools/doc_converter/docs/IMPLEMENTATION_PLAN.md) |
| qr_code_generator | 텍스트/URL을 입력받아 QR 코드 이미지를 생성하고, 미리보기 확인 후 PNG로 저장하는 GUI 도구 | 개발중 (PRD 승인, 구현 예정) | [tools/qr_code_generator](tools/qr_code_generator) | [PRD](tools/qr_code_generator/docs/PRD.md) |
