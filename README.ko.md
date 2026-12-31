# muse-cutcheck

[English](README.md) · [日本語](README.ja.md) · [简体中文](README.zh-CN.md) · [한국어](README.ko.md)

**내보내기 전에 모든 컷의 마지막 한 프레임과 다음 첫 프레임을 나란히 보세요.**

세로 영상을 내 컴퓨터에서 편집합니다. `review.html`에서 시각을 누르면 장면이 바뀌기 직전부터 재생돼 손동작이나 시선이 어긋나는 곳을 찾기 쉽습니다.

![전후 비교 영상 보기](docs/compare.gif)

[전후 비교 영상 보기 · MP4](docs/compare.mp4) · 2초에 왼쪽 화면이 검게 변합니다. 오른쪽은 두 번째 컷의 `start`를 0에서 12로 바꿔 앞부분 0.5초를 건너뛰었습니다. 24fps 기준으로 검은 화면 경고가 사라졌습니다. 최종 판단은 편집자가 합니다.

| 편집 | 검토 | 출력 |
| --- | --- | --- |
| 프레임 단위로 자르고 사진·교체 음성·자막 배치 | 540p에서 검은 화면, 화면 정지, 무음, 음량 피크 확인 | 원본으로 1080 × 1920 출력. 검토 후 소스나 편집표가 바뀌면 중단 |

[MIT](LICENSE) · v0.1.0

자동 테스트는 두 컷을 편집하고 경계 프레임과 자막을 확인한 다음 1080 × 1920 MP4를 내보내 다시 검사합니다. FFmpeg와 선택 사항인 Pillow에는 각각의 라이선스가 적용됩니다.

## 예제 재현하기

이 선택 예제에만 Pillow가 필요합니다. Pillow 10 이상이 설치된 Python 환경에서 FFmpeg를 실행할 수 있게 준비하세요. 예제는 작은 테스트 잡음이 담긴 영상 두 개를 로컬에서 만듭니다. 위 비교 영상은 무음입니다.

~~~sh
python3 -I -B demo.py demo-run
~~~

`demo-run/before/review.html` → `demo-run/after/review.html`

브라우저에서 두 보고서를 열어 2초의 컷과 각 audit.json의 review 목록을 비교하세요. 다시 실행할 때는 새 폴더 이름을 쓰세요.

## 내 영상 없이 시험하기

Python 3.10 이상과 FFmpeg, ffprobe가 필요합니다. 별도 파이썬 패키지나 계정은 필요 없습니다. 시험용 화면과 잡음은 임시 폴더에서 생성합니다.

~~~sh
python3 -I -B cutcheck.py check
python3 -I -B test_cutcheck.py
~~~

## 첫 6초 영상 만들기

[편집 예시](example.json)와 같은 폴더에 소리가 있는 24fps 영상 `clip.mp4` 3초 이상, 사진 `still.png`, 녹음 `voice.wav` 3초 이내를 준비하세요. 두 컷은 각각 72프레임입니다. 자막은 각 컷의 첫 프레임을 0으로 세고 종료 프레임은 제외합니다.

~~~sh
python3 -I -B cutcheck.py preview example.json proof01
python3 -I -B cutcheck.py final example.json export01 --reviewed proof01
python3 -I -B cutcheck.py audit export01/master.mp4 check01
~~~

preview 실행 후 `proof01/review.html`을 열어 이음새와 소리, 자막 파일을 확인하고 final을 실행하세요. 화면에 자막을 입히려면 libass 지원 FFmpeg를 쓰고 `burn`을 true로, `font`를 설치된 한글 글꼴 이름으로 지정하세요.

종료 코드 2는 원인 확인이 필요합니다. REVIEW가 떠도 발음과 자막 가독성은 직접 확인하세요. 출력은 매번 새 폴더를 쓰며 자동 게시하지 않습니다.
