# Third-Party Notices

This application incorporates a pretrained object detection
model and its Python inference helper from OpenCV Zoo.

## Included Components

### NanoDet

- Model: NanoDet-m-plus-1.5x_416
- License: Apache License 2.0
- Source: https://huggingface.co/opencv/object_detection_nanodet
- Contributor: Sri Siddarth Chakaravarthy
- Organization: OpenCV

Included files:

- models/object_detection_nanodet_2022nov.onnx
- models/nanodet.py
- models/LICENSE.txt

Upstream file revisions:

- Model: 81a2a35
- Python helper: f41989a

Model SHA-256:

4b82da9944b88577175ee23a459dce2e26e6e4be573def65b1055dc2d9720186

The pretrained model and inference helper originate from
OpenCV Zoo and are not original components of this application.

The original Apache 2.0 license is retained in
models/LICENSE.txt.

## Runtime Dependencies

### OpenCV Python

- Package: opencv-python
- Version: 4.14.0.94
- Packaging scripts: MIT License
- OpenCV library: Apache License 2.0
- Source: https://pypi.org/project/opencv-python/4.14.0.94/

OpenCV wheels contain additional third-party components,
including FFmpeg. Their respective licenses accompany
the installed package.

### NumPy

- Package: numpy
- Version: 2.5.5
- Primary license: BSD 3-Clause
- Source: https://pypi.org/project/numpy/2.5.5/

NumPy's distribution contains additional components subject
to their respective licenses.

## Optional Build Dependency

### PyInstaller

- Package: pyinstaller
- Version: 6.22.3
- License: GPL-2.0-or-later with a special exception
- Source: https://pypi.org/project/pyinstaller/6.22.3/

PyInstaller is used optionally to build a local Windows
executable. It is not required to run the Python source.

## Standard Library Components

The application also uses Python standard library components,
including Tkinter and SQLite interfaces, provided through
the local Python installation.

## Distribution

This repository is intended for educational and professional
portfolio purposes.

The repository distributes application source code and the
attributed NanoDet model and inference helper.

Python dependencies are installed separately using the
provided requirements files.

Compiled application executables, bundled Python runtimes,
dependency binaries, and locally generated build outputs
are not distributed through this repository.

Third-party components remain subject to their respective
licenses.