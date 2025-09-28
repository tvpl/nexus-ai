"""
Setup script para o Nexus AI Engine.
"""

from setuptools import setup, find_packages
import os

# Ler o README para a descrição longa
with open("README.md", "r", encoding="utf-8") as fh:
    long_description = fh.read()

# Ler os requirements
with open("requirements.txt", "r", encoding="utf-8") as fh:
    requirements = [line.strip() for line in fh if line.strip() and not line.startswith("#")]

setup(
    name="nexus-ai-engine",
    version="1.0.0",
    author="Nexus AI Team",
    author_email="contact@nexus-ai.dev",
    description="Um framework de IA multi-agente modular e extensível",
    long_description=long_description,
    long_description_content_type="text/markdown",
    url="https://github.com/nexus-ai/nexus-ai-engine",
    packages=find_packages(),
    classifiers=[
        "Development Status :: 4 - Beta",
        "Intended Audience :: Developers",
        "License :: OSI Approved :: MIT License",
        "Operating System :: OS Independent",
        "Programming Language :: Python :: 3",
        "Programming Language :: Python :: 3.8",
        "Programming Language :: Python :: 3.9",
        "Programming Language :: Python :: 3.10",
        "Programming Language :: Python :: 3.11",
        "Programming Language :: Python :: 3.12",
        "Topic :: Scientific/Engineering :: Artificial Intelligence",
        "Topic :: Software Development :: Libraries :: Python Modules",
    ],
    python_requires=">=3.8",
    install_requires=requirements,
    extras_require={
        "dev": [
            "pytest>=6.0.0",
            "pytest-cov>=3.0.0",
            "black>=22.0.0",
            "flake8>=4.0.0",
        ],
        "web": [
            "flask>=2.0.0",
        ],
        "full": [
            "reportlab>=3.6.0",
            "weasyprint>=54.0",
            "scikit-learn>=1.0.0",
            "plotly>=5.0.0",
            "beautifulsoup4>=4.10.0",
            "selenium>=4.0.0",
            "sqlalchemy>=1.4.0",
            "slack-sdk>=3.0.0",
            "openpyxl>=3.0.0",
            "python-docx>=0.8.11",
            "PyPDF2>=2.0.0",
            "Pillow>=8.0.0",
            "opencv-python>=4.5.0",
            "speechrecognition>=3.8.0",
            "pydub>=0.25.0",
            "spacy>=3.4.0",
            "nltk>=3.7",
            "fastapi>=0.70.0",
            "uvicorn>=0.15.0",
        ],
    },
    entry_points={
        "console_scripts": [
            "nexus=main:main",
            "nexus-web=nexus.web_ui:main",
        ],
    },
    include_package_data=True,
    package_data={
        "nexus": ["*.yaml", "*.yml"],
    },
    project_urls={
        "Bug Reports": "https://github.com/nexus-ai/nexus-ai-engine/issues",
        "Source": "https://github.com/nexus-ai/nexus-ai-engine",
        "Documentation": "https://nexus-ai.readthedocs.io/",
    },
)
