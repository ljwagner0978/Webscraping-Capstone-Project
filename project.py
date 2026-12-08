import pandas as pd
import numpy as np
from datetime import datetime
from selenium import webdriver
from selenium.webdriver.chrome.service import Service as ChromeService
from webdriver_manager.chrome import ChromeDriverManager
from selenium.webdriver.common.by import By
from selenium.common.exceptions import NoSuchElementException
from selenium.webdriver.support.ui import WebDriverWait, Select

driver = webdriver.Chrome(service=ChromeService(ChromeDriverManager().install()))
driver.get("https://www.timeanddate.com/weather/")

results = []
condition = False

try:
    wait = WebDriverWait(driver, 20)
    categories = ["africa", "namerica", "samerica", "asia", "australasia", "europe", "worldwide"]
    fixed_categories = ["Africa", "North America", "South America", "Asia", "Australia/Pacific", "Europe", "Worldwide"]
    for category in categories:
        dropdown = driver.find_element(By.NAME, "continent")
        Select(dropdown).select_by_value(category)
        if category == "asia":
            settings = ["capitals", "popular", "most"]
        else:
            settings = ["capitals", "popular", "most", "some"]
        for setting in settings:
            dropdown2 = driver.find_element(By.NAME, "low")
            Select(dropdown2).select_by_value(setting)
            button = driver.find_element(By.CSS_SELECTOR, "button.tad-weather-table-controls__update-button")
            button.click()
            wait.until(lambda d: d.execute_script("return document.readyState") == "complete")
            weather = driver.find_elements(By.XPATH,'//table/tbody/tr')
    
            for cities in weather:
                try: 
                    city_name = cities.find_element(By.CLASS_NAME, "tad-weather-table__city-cell").text
                    country_name = cities.find_element(By.CLASS_NAME, "tad-weather-table__country-cell").text
                    temperature = cities.find_element(By.CLASS_NAME, "tad-weather-table__temperature-cell").text
                    weather_data = cities.find_element(By.CLASS_NAME, "tad-weather-table__tooltip-wrapper").get_attribute('data-tooltip')
                    wind_speed = cities.find_element(By.CLASS_NAME, "tad-weather-table__wind-cell").text
                    time = cities.find_element(By.CLASS_NAME, "tad-weather-table__time-cell").text
                    if any(record.get("City") == city_name for record in results):
                        continue
                    else:
                        new_dict = {
                            "City": city_name if city_name else np.nan,
                            "Country": country_name if country_name else np.nan,
                            "Temperature": temperature if temperature else np.nan,
                            "Weather": weather_data if weather_data else np.nan,
                            "Wind Speed": wind_speed if wind_speed else np.nan,
                            "Time": time if time else np.nan,
                            "Capital": "Yes" if setting == "capitals" else "No",
                        }   
                        results.append(new_dict)
                except NoSuchElementException:
                    continue
                
        results_df = pd.DataFrame(results)
        print(results_df)

        clean_data = results_df.copy()
        clean_data = clean_data.drop_duplicates()

        # This is the dataset created from webscraping before cleaning, transformations, and aggregations
        print(clean_data.info())
        print(clean_data.head(10))

        # Data cleaning

        # Replacing invalid entries for windspeed, temperature, and weather
        clean_data['Wind Speed'] = clean_data['Wind Speed'].replace(['?\nNot available', np.nan], "unknown")
        clean_data['Temperature'] = clean_data['Temperature'].replace(['?', np.nan], "unknown")
        clean_data['Temperature'] = clean_data['Temperature'].replace(['Â°F'], "°F")
        clean_data['Weather'] = clean_data['Weather'].replace(['?', np.nan, '', ' '], "unknown")
        

        # Subsetting to remove Cities without names and valid weather
        valid_cities_data = clean_data[clean_data['City'] != "Not Available"]
        df_data = valid_cities_data[valid_cities_data['Weather'] != "unknown"]

        # Adding Year-Week value to better capture date data
        df_data['Year/Week'] = datetime.now().strftime('%Y-w%V')

        # Creating Weather Aggregate dataset
        df_data['Weather-Simplified'] = df_data['Weather'].str.split(".").str[0]
        agg_df= df_data.groupby(['Weather-Simplified']).agg({'City': 'count'})
        
        # Adding region variable to dataset by using the "fixed categories" list
        x = categories.index(category)
        df_data['Region'] = fixed_categories[x]

        # Showing the 10 most frequent current weather patterns across the dataset
        agg_df = agg_df.sort_values(by='City',ascending=False)
        print(f"\nMost common weather patterns in {fixed_categories[x]}")
        print(agg_df.head(10))

        # Renaming column for better accuracy
        df_data = df_data.rename(columns = {"Time": "Time-Scraped"})

        # After transformations, the primary dataset now has new columns and bad data has been removed
        print(df_data.info())
    
        # Creating new column for SQL usage
        df_data['Day'] = df_data['Time-Scraped'].str.split(" ").str[0]

        df_data.to_csv(f"weather-{category}.csv", sep = ",", index=False)
           
except Exception as e:
    print(f"{e}")


# Creating SQL database

import sqlite3

with sqlite3.connect("weather.db") as conn:
    
    conn.execute("PRAGMA foreign_keys = 1")
    cursor = conn.cursor()
    
    
    africa_data = pd.read_csv('weather-africa.csv')
    africa_data.to_sql(name='africa_cities', con=conn, if_exists='replace', index=False)
    
    namerica_data = pd.read_csv('weather-namerica.csv')
    namerica_data.to_sql(name='na_cities', con=conn, if_exists='replace', index=False)
    
    samerica_data = pd.read_csv('weather-samerica.csv')
    samerica_data.to_sql(name='sa_cities', con=conn, if_exists='replace', index=False)
    
    asia_data = pd.read_csv('weather-asia.csv')
    asia_data.to_sql(name='asia_cities', con=conn, if_exists='replace', index=False)
    
    australasia_data = pd.read_csv('weather-australasia.csv')
    australasia_data.to_sql(name='aus_pacific_cities', con=conn, if_exists='replace', index=False)
    
    europe_data = pd.read_csv('weather-europe.csv')
    europe_data.to_sql(name='europe_cities', con=conn, if_exists='replace', index=False)

    worldwide_data = pd.read_csv('weather-worldwide.csv')
    worldwide_data.to_sql(name='worldwide_cities', con=conn, if_exists='replace', index=False)
    
    def add_country(cursor, name):
        try:
            cursor.execute("INSERT INTO countries (country_name) VALUES (?)", (name,))
        except sqlite3.IntegrityError:
            print(f"{name} is already in the database.")
            
    def add_weekday(cursor, name):
            try:
                cursor.execute("INSERT INTO weekdays (week_day_name) VALUES (?)", (name,))
            except sqlite3.IntegrityError:
                print(f"{name} is already in the database.")
    
    def add_weather(cursor, name):
        try:
            cursor.execute("INSERT INTO weather (weather_name) VALUES (?)", (name,))
        except sqlite3.IntegrityError:
            print(f"{name} is already in the database.")
            
    def add_city(cursor, city_name, country_name, weather_name, week_day_name):
        try:
            cursor.execute("SELECT city_name FROM cities WHERE city_name = ?", (city_name,))
            results = cursor.fetchall()
            if len(results) == 0:
                cursor.execute("SELECT country_id FROM countries WHERE country_name = ?", (country_name,)) 
                results = cursor.fetchall()
                if len(results) > 0:
                    country_id = results[0][0]
                else:
                    print(f"There was no country named {country_name}.")
                    return
                cursor.execute("SELECT weather_id FROM weather WHERE weather_name = ?", (weather_name,)) 
                results = cursor.fetchall()
                if len(results) > 0:
                    weather_id = results[0][0]
                else:
                    print(f"There was no weather named {weather_name}.")
                    return
                cursor.execute("SELECT week_day_id FROM weekdays WHERE week_day_name = ?", (week_day_name,)) 
                results = cursor.fetchall()
                if len(results) > 0:
                    week_day_id = results[0][0]
                else:
                    print(f"There was no week day named {week_day_name}.")
                    return
                cursor.execute("INSERT INTO cities (city_name, country_id, weather_id, week_day_id) VALUES (?,?,?,?)", (city_name, country_id, weather_id, week_day_id))
            else:
                print("Duplicate record found.")
                return
        except sqlite3.IntegrityError:
            print(f"{city_name} is already in the database.")

    try:
        cursor.execute("""
                        CREATE TABLE IF NOT EXISTS countries (
                        country_id INTEGER PRIMARY KEY,
                        country_name TEXT NOT NULL UNIQUE
                        )
                        """)
            
        cursor.execute("""
                        CREATE TABLE IF NOT EXISTS weather (
                        weather_id INTEGER PRIMARY KEY,
                        weather_name TEXT NOT NULL UNIQUE
                        )
                        """)
        cursor.execute("""
                        CREATE TABLE IF NOT EXISTS weekdays (
                        week_day_id INTEGER PRIMARY KEY,
                        week_day_name TEXT NOT NULL UNIQUE
                        )
                        """)
        
        cursor.execute("""
                    CREATE TABLE IF NOT EXISTS cities (
                    city_id INTEGER PRIMARY KEY,
                    city_name TEXT NOT NULL UNIQUE,
                    country_id INTEGER,
                    weather_id INTEGER,
                    week_day_id INTEGER,
                    FOREIGN KEY (country_id) REFERENCES countries (country_id),
                    FOREIGN KEY (weather_id) REFERENCES weather (weather_id),
                    FOREIGN KEY (week_day_id) REFERENCES weekdays (week_day_id)
                    )
                """)
        
        add_weekday(cursor, 'Mon')
        add_weekday(cursor, 'Tue')
        add_weekday(cursor, 'Wed')
        add_weekday(cursor, 'Thu')
        add_weekday(cursor, 'Fri')
        add_weekday(cursor, 'Sat')
        add_weekday(cursor, 'Sun')
        
        common_countries = df_data["Country"].drop_duplicates().reset_index(drop=True)
        for i in range(len(common_countries)):
            add_country(cursor, common_countries.iloc[i])
            
        common_weather = df_data['Weather-Simplified'].drop_duplicates().reset_index(drop=True)
        for i in range(len(common_weather)):
            add_weather(cursor, common_weather.iloc[i])
            
        for i in range(len(df_data)):
            add_city(cursor, df_data.iloc[i]["City"], df_data.iloc[i]["Country"], df_data.iloc[i]['Weather-Simplified'], df_data.iloc[i]['Day'])
            
        # Just a test to ensure everything is functioning properly
        
        cursor.execute("SELECT p.city_name FROM cities p INNER JOIN countries c ON p.country_id=c.country_id WHERE c.country_name = 'USA'")
        result = cursor.fetchall()
        print("\nCities in the United States:")
        for row in result:
            print(row[0])

    except sqlite3.IntegrityError:
        print(f"Something went wrong.")  

conn.commit()
conn.close()  