from setuptools import setup, find_packages

setup(
    name="distributed-sync-system",
    version="1.0.0",
    description="A comprehensive distributed synchronization system",
    author="Your Name",
    packages=find_packages(),
    install_requires=[
        "aiohttp==3.9.1",
        "redis==5.0.1",
        "pytest==7.4.3",
        "pytest-asyncio==0.21.1",
        "locust==2.17.0",
        "python-dotenv==1.0.0",
    ],
    python_requires=">=3.8",
)
