from setuptools import setup, find_packages

setup(
    name="utility-alpha-content-factory",
    version="0.1.0",
    packages=find_packages(),
    install_requires=[
        "requests",
        "google-api-python-client",
        "google-auth-oauthlib",
        "pydub",
    ],
)
