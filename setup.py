from setuptools import setup

setup(
    name="habit-tracker",
    version="1.0.0",
    py_modules=["habit_tracker"],
    install_requires=[
        "typer==0.29.1",
        "rich==15.0.0",
    ],
    entry_points={
        "console_scripts": [
            "habit-tracker=habit_tracker:app",
        ],
    },
    author="ionisingTuna",
    description="A CLI tool to track daily habits and build streaks",
    python_requires=">=3.10",
)
