# TOPST Embedded Linux

TOPST D3 메인 코어용 Yocto 작업 환경의 설정과 빌드 산출물을 대조하는 기록입니다. 보드용 소스 트리를 따로 준비한 뒤 로컬 설정과 이 저장소의 기준값이 일치하는지 검사할 수 있습니다.

## 구성

| 항목 | 확인한 값 |
| --- | --- |
| 머신 / 배포판 | `tcc8050-main` / `poky-topst-systemd` |
| 대상 아키텍처 | AArch64 |
| 패키지 형식 | RPM |
| 구성 요소 | USB 웹캠, OpenCV, Wayland, Vulkan, Qt 예제 |
| 레이어 | [적용 순서 11개](config/layers.txt) · [소스 트리 7개의 Git 리비전](config/layer-revisions.txt) |

[메인 코어 설정 발췌본](config/maincore.conf.example)은 로컬 경로, 계정 정보, 디버그용 이미지 옵션을 제외했습니다. 전체 `local.conf`를 대체하지 않습니다. 사용 중인 BSP의 기본값 및 문법과 비교해 필요한 항목만 적용하세요.

## 검사 도구

Python 3 표준 라이브러리로 동작합니다. [검사 스크립트](tools/check.py)는 설정 파일을 실행하거나 압축을 해제하지 않습니다.

```bash
python3 tools/check.py
python3 tools/check.py --workspace "$TOPST_ROOT"
python3 tools/check.py --archive "$BUILD_EXPORT"
```

`TOPST_ROOT`는 `yocto/`와 `build-main/`이 있는 작업 경로, `BUILD_EXPORT`는 기존 tar 백업의 경로입니다. 첫 명령은 제공한 기준값만 검사합니다. 두 번째는 실제 레이어 경로, 순서, Git 리비전, 주요 설정을 대조합니다. 마지막은 압축본의 `build-main/tmp/deploy` 아래에서 산출물 종류별 수량을 확인합니다.

이 검사는 단순 대입문을 비교합니다. BitBake가 확장한 최종 변수 값은 별도로 확인해야 합니다.

## 기존 환경에서 빌드하는 순서

공급사의 BSP와 도구를 준비하고 라이선스 조건을 검토한 뒤 메인 코어 빌드 구성이 준비된 작업 폴더에서 실행합니다. 기존 작업 환경의 설정을 덮어쓰지 않도록 별도 빌드 디렉터리를 이용하세요.

```bash
cd "$TOPST_ROOT"
source yocto/poky/oe-init-build-env build-main
bitbake -e topst | grep -E '^(MACHINE|DISTRO|PACKAGE_CLASSES)='
bitbake topst
```

빌드 결과는 `tmp/deploy/images/`와 `tmp/deploy/rpm/`에서 확인합니다. SDK가 별도로 필요하면 해당 BSP에서 지원하는 이미지 레시피와 SDK 태스크를 확인하세요.

## 확인 결과

실제 작업 폴더의 주요 설정과 레이어 11개를 대조했습니다. 기존 백업의 배포 디렉터리에서 RPM 8,393개, 초기 루트 파일시스템 CPIO 1개, AArch64 SDK 설치 스크립트 1개와 매니페스트 5개를 확인했습니다.

이 기록은 설정 및 파일 목록 대조 결과입니다. 새 이미지 빌드, SDK 설치, 보드 부팅은 이번에 수행하지 않았습니다. 공급사 코드와 펌웨어, SDK, 설치 파일은 이 저장소에 포함하지 않습니다.
