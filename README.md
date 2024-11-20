![Qatouch integration with pytest](https://github.com/MohamedRaslan/pyqatouch/blob/main/doc/images/pyqatouch.png?raw=true "Qatouch integration with pytest")

---

[![PyPI](https://img.shields.io/pypi/v/pyqatouch?color=blue&label=version&logo=python&logoColor=blue)](https://pypi.org/project/pyqatouch/) [![Downloads](https://static.pepy.tech/personalized-badge/pyqatouch?period=total&units=international_system&left_color=grey&right_color=blue&left_text=downloads)](https://pepy.tech/project/pyqatouch)[![Python package](https://github.com/MohamedRaslan/pyqatouch/actions/workflows/code-test.yml/badge.svg)](https://github.com/MohamedRaslan/pyqatouch/actions/workflows/code-test.yml) [![codecov](https://codecov.io/gh/MohamedRaslan/pyqatouch/branch/main/graph/badge.svg?token=SD4WWNE48S)](https://codecov.io/gh/MohamedRaslan/pyqatouch)

[![GitHub stars](https://img.shields.io/github/stars/MohamedRaslan/pyqatouch)](https://github.com/MohamedRaslan/pyqatouch/stargazers) [![GitHub forks](https://img.shields.io/github/forks/MohamedRaslan/pyqatouch)](https://github.com/MohamedRaslan/pyqatouch/network) [![GitHub issues](https://img.shields.io/github/issues/MohamedRaslan/pyqatouch)](https://github.com/MohamedRaslan/pyqatouch/issues) [![GitHub Release Date](https://img.shields.io/github/release-date/mohamedraslan/pyqatouch)](https://github.com/MohamedRaslan/pyqatouch/releases) [![GitHub code size in bytes](https://img.shields.io/github/languages/code-size/mohamedraslan/pyqatouch)](https://github.com/MohamedRaslan/pyqatouch)

# pyqatouch

### Install the git hook scripts

run 'pre-commit install' to set up the git hook scripts
'''shell
pre-commit install --hook-type commit-msg
'''
<https://pawamoy.github.io/git-changelog/usage/>
<https://github.com/pawamoy/git-changelog>

# pyqatouch

Pytest plugin for uploading test results to your QA Touch Testrun.

## Features

- It only will upload the test results to the specified testrun in your Qatouch portal

## Installation

You can install "pyqatouch" via **[pip](https://pypi.org/project/pip/)** from **[PyPI](https://pypi.org/project/pyqatouch/)**::

```shell
pip install pyqatouch
```

## Usage

```python
from pytest_qatouch import qatouch


@qatouch.TR(10)
def test_for_testcase_number0010():
    assert True

@qatouch.TR(9)
def test_for_testcase_number0009():
    assert False
```

And If you want to use it with a parameterized tests , you can do as the example below.

```python
import pytest
from pytest_qatouch import qatouch

@pytest.mark.parametrize(
    "num1,num2",
    [
        (9, 8),
        pytest.param(8, 10, marks=qatouch.TR(2)),
        pytest.param(0, 10, marks=qatouch.TR(10)),
        pytest.param(1, 4, marks=qatouch.TR(9)),
    ],
)
def test_sum_greater_than10(num1, num2):
    assert num1+num2 >= 10
```

### Configuration

You can use a **config file** or pass it to `pytest` as **command line options**.

#### Config file

`pytest.ini` or `setup.cfg` **[pytest configuration](https://docs.pytest.org/en/latest/customize.html)**

```ini
[pytest]
qatouch (string):                        Enable the qatouch plugin (Set it to 'True' to enable it)
qatouch-subdomain (string):              Your qatouch submodule name (i.e <your_subdomain>.qatouch.com)
qatouch-api-token (string):              Your qatouch API token
qatouch-project-key (string):            The qatouch project key
qatouch-testrun-key (string):            The testrun key in qatouch project
```

#### Command line options

```bash
--qatouch                        Enable the qatouch plugin (Set it to 'True' to enable it)
--qatouch-subdomain              Your qatouch submodule name (i.e <your_subdomain>.qatouch.com)
--qatouch-api-token              Your qatouch API token
--qatouch-project-key            The qatouch project key
--qatouch-testrun-key            The testrun key in qatouch project
```

## User guide

For further documentation see **[wiki](https://github.com/MohamedRaslan/pyqatouch/wiki)** and checkout this video:
[![Qatouch integration with pytest](https://github.com/MohamedRaslan/pyqatouch/blob/main/doc/images/Thumbnail.png?raw=true)](https://www.youtube.com/watch?v=tC_qbNr_M0k "Qatouch integration with pytest")

## Issues

If you encounter any problems, please **[file an issue](https://github.com/MohamedRaslan/pyqatouch/issues)** along with a detailed description.

## Contributing

Contributions are very welcome.

## Development

To start development, I am using **[pdm](https://pdm-project.org/)** so use the following commands to start:

```shell
# Create virtual environment
pdm venv create 3.9

# Install all the needed dependencies
pdm install -v --venv in-project
```
