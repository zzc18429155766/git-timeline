from setuptools import setup, find_packages

setup(
    name="git-timeline-cli",
    version="1.0.0",
    author="Alan Zhang",
    author_email="zzc18429155766@gmail.com",
    description="Visualize git history as a beautiful interactive timeline",
    long_description=open("README.md", "r", encoding="utf-8").read(),
    long_description_content_type="text/markdown",
    url="https://github.com/zzc18429155766/git-timeline",
    project_urls={
        "Bug Tracker": "https://github.com/zzc18429155766/git-timeline/issues",
        "Documentation": "https://github.com/zzc18429155766/git-timeline#readme",
        "Source Code": "https://github.com/zzc18429155766/git-timeline",
    },
    packages=find_packages(),
    classifiers=[
        "Development Status :: 5 - Production/Stable",
        "Intended Audience :: Developers",
        "Topic :: Software Development :: Version Control :: Git",
        "Topic :: Utilities",
        "License :: OSI Approved :: MIT License",
        "Programming Language :: Python :: 3",
        "Operating System :: OS Independent",
    ],
    python_requires=">=3.8",
    install_requires=["click"],
    entry_points={
        "console_scripts": [
            "git-timeline=git_timeline.cli:main",
        ],
    },
)
