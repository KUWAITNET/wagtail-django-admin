#!/usr/bin/env python
import os
import re
import sys

try:
    from setuptools import find_packages, setup
except ImportError:
    from distutils.core import setup
    find_packages = None


def get_version(*file_paths):
    """Retrieves the version from wagtail_django_admin/__init__.py"""
    filename = os.path.join(os.path.dirname(__file__), *file_paths)
    version_file = open(filename).read()
    version_match = re.search(r"^__version__ = ['\"]([^'\"]*)['\"]",
                              version_file, re.M)
    if version_match:
        return version_match.group(1)
    raise RuntimeError('Unable to find version string.')


version = get_version("wagtail_django_admin", "__init__.py")

if sys.argv[-1] == 'publish':
    try:
        import wheel
        print("Wheel version: ", wheel.__version__)
    except ImportError:
        print('Wheel library missing. Please run "pip install wheel"')
        sys.exit()
    os.system('python setup.py sdist upload')
    os.system('python setup.py bdist_wheel upload')
    sys.exit()

if sys.argv[-1] == 'tag':
    print("Tagging the version on git:")
    os.system("git tag -a {} -m 'version {}'".format(version, version))
    os.system("git push --tags")
    sys.exit()

readme = open('README.rst').read()
history = open('HISTORY.rst').read().replace('.. :changelog:', '')

setup(
    name='wagtail-django-admin',
    version=version,
    description=""" A Django app to integrate django admin to wagtail admin.""",
    long_description=readme + '\n\n' + history,
    author='Ahmed ElBahnihi',
    author_email='abahnihi@gmail.com',
    url='https://github.com/abahnihi/wagtail-django-admin',
    packages=(
        find_packages(include=["wagtail_django_admin", "wagtail_django_admin.*"])
        if find_packages
        else ["wagtail_django_admin"]
    ),
    package_data={
        "wagtail_django_admin": [
            "templates/**/*",
            "static/**/*",
        ],
    },
    include_package_data=True,
    install_requires=[
    ],
    license="MIT",
    zip_safe=False,
    keywords='wagtail_django_admin',
    classifiers=[
        'Development Status :: 3 - Alpha',
        'Framework :: Django :: 2.2',
        'Intended Audience :: Developers',
        'License :: OSI Approved :: BSD License',
        'Natural Language :: English',
        'Programming Language :: Python :: 2',
        'Programming Language :: Python :: 2.7',
        'Programming Language :: Python :: 3',
        'Programming Language :: Python :: 3.5',
        'Programming Language :: Python :: 3.6',
    ],
)