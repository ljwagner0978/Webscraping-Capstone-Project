# Realtime Weather Stats by Region Project

This program provides a real-time weather dashboard regarding weather statistics by region, as selected by the user. The relevant weather stats include: temperature, windspeed, weather pattern, and weather condition. This repository consists of two python files: project.py and dashboard_app.py:

project.py contains the webscraping and sql database schema creation code. dashboard_app.py contains the streamlit code for the dashboard creation.

## Relevant website

This project uses the [TIME AND DATE](https://www.timeanddate.com/weather/) website.

## Installation

1. Clone this repository:
   ```bash
   git clone https://github.com/ljwagner0978/Webscraping-Capstone-Project.git
   cd Webscraping-Capstone-Project
   ```

2. Create and activate a virtual environment:
   ```bash
   python -m venv .venv
   source .venv/bin/activate      # macOS/Linux
   # .venv\Scripts\activate       # Windows
   ```

3. Install dependencies:
   ```bash
   pip install -r requirements.txt
   ```

## Usage

Run python project.py, afterwards, run dashboard_app.py

Please note, you will come across this output in the console after running project.py:

US Minor Outlying Islands is already in the database.
Netherlands is already in the database.
Russia is already in the database.
Turkey is already in the database.
Cyprus is already in the database.

This is due to the fact that these countries/territories have cities in two or more different continents, and as such, there is overlap.

## Visualization

Running dashboard_app.py should produce the image shown here, however, with stats relating to when the user scraped the data:

<img width="1917" height="905" alt="image" src="https://github.com/user-attachments/assets/c50fafce-ae60-455f-9f32-c12484e7ce65" />

The main purpose of this dashboard is to comprehensively show weather trends by region and to provide weather stats by country for each city.

Thanks for reading!
```This is a Read ME file.
