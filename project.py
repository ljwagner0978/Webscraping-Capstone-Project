import pandas as pd
import numpy as np
from datetime import datetime
from selenium import webdriver
from selenium.webdriver.chrome.service import Service as ChromeService
from webdriver_manager.chrome import ChromeDriverManager
from selenium.webdriver.common.by import By
from selenium.common.exceptions import NoSuchElementException
from selenium.webdriver.support.ui import WebDriverWait, Select
import sqlite3

# Initiating driver for webscraping

driver = webdriver.Chrome(service=ChromeService(ChromeDriverManager().install()))
driver.get("https://www.timeanddate.com/weather/")

def get_weather_data():
    try:
        wait = WebDriverWait(driver, 20)
        
        # Utilizing website categories for continents to pull data
        categories = ["africa", "namerica", "samerica", "asia", "australasia", "europe", "worldwide"]
        # Reformatted categories, to be used in data cleaning later
        fixed_categories = ["Africa", "North America", "South America", "Asia", "Australia/Pacific", "Europe", "Worldwide"]
        
        # Automating the selection of the drop downs for region (category) and popularlity (setting) for each region
        # Next, the "Update results" button is clicked and the information is scraped
        for category in categories:
            # This empty list will store all information scraped for each city, it resets once the category is complete
            results1 = []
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
                # Scraping all relevant information to a dict for each city
                for cities in weather:
                    try: 
                        city_name = cities.find_element(By.CLASS_NAME, "tad-weather-table__city-cell").text
                        country_name = cities.find_element(By.CLASS_NAME, "tad-weather-table__country-cell").text
                        temperature = cities.find_element(By.CLASS_NAME, "tad-weather-table__temperature-cell").text
                        weather_data = cities.find_element(By.CLASS_NAME, "tad-weather-table__tooltip-wrapper").get_attribute('data-tooltip')
                        wind_speed = cities.find_element(By.CLASS_NAME, "tad-weather-table__wind-cell").text
                        time = cities.find_element(By.CLASS_NAME, "tad-weather-table__time-cell").text
                        if any(record.get("City") == city_name for record in results1):
                            continue
                        else:
                            new_dict = {
                                "city_name": city_name if city_name else np.nan,
                                "country_name": country_name if country_name else np.nan,
                                "temperature": temperature if temperature else np.nan,
                                "weather": weather_data if weather_data else np.nan,
                                "windspeed": wind_speed if wind_speed else np.nan,
                                "is_capital": "Yes" if setting == "capitals" else "No",
                                "time": time if time else np.nan
                            }
                            results1.append(new_dict)
                    except NoSuchElementException:
                        continue
                
            results_df = pd.DataFrame(results1)
            print(results_df)

            clean_data = results_df.copy()
            clean_data = clean_data.drop_duplicates()

            # This is the dataset created from webscraping before cleaning, transformations, and aggregations
            print(f"\n{category}-dataset info:")
            print(clean_data.info())
            print(clean_data.head(10))

            # Data cleaning

            # Replacing invalid entries for windspeed, temperature, and weather
            clean_data['windspeed'] = clean_data['windspeed'].replace(['?\nNot available'], np.nan)
            clean_data['windspeed'] = clean_data['windspeed'].str.split(" ").str[0]
            clean_data['windspeed'] = pd.to_numeric(clean_data['windspeed'], downcast='integer', errors = "coerce") 
            
            clean_data['temperature'] = clean_data['temperature'].replace(['?'], np.nan)
            clean_data['temperature'] = clean_data['temperature'].str.split(" ").str[0]
            clean_data['temperature'] = pd.to_numeric(clean_data['temperature'], downcast='integer', errors = "coerce") 
            clean_data['weather'] = clean_data['weather'].replace(['?', np.nan, '', ' '], "unknown")
        

            # Subsetting to remove Cities without names and valid weather
            valid_cities_data = clean_data[clean_data['city_name'] != "Not Available"]
            df_data = valid_cities_data[valid_cities_data['weather'] != "unknown"]
            
            # Adding Year-Week value to better capture date data appending it to the 'time' column
            df_data['year_week'] = datetime.now().strftime('%Y-w%V')
            df_data['time'] = df_data['time'] + " " + df_data['year_week']
            df_data = df_data.drop(columns = ['year_week'])
            
            # Capturing the reformatted category value (e.g. North America) by using the index of the categories list
            x = categories.index(category)

            # Creating Weather Aggregate dataset
            df_data['weather_outlook'] = df_data['weather'].str.split(".").str[0].str.strip()
            df_data['weather_condition'] = df_data['weather'].str.split(".").str[1].str.strip()
            agg_df= df_data.groupby(['weather_outlook']).agg({'city_name': 'count'})

            # Showing the 10 most frequent current weather patterns across the dataset
            agg_df = agg_df.sort_values(by='city_name',ascending=False)
            print(f"\nMost common weather patterns in {fixed_categories[x]}:")
            print(agg_df.head(10))

            # Renaming column for better accuracy
            df_data = df_data.rename(columns = {"time": "time_scraped"})
            
            # Adding region variable to dataset by using the "fixed categories" list
            df_data['region_name'] = fixed_categories[x]

            # After transformations, the primary dataset now has new columns and bad data has been removed
            print(df_data.info())

            df_data.to_csv(f"weather-{category}.csv", sep = ",", index=False)
           
    except Exception as e:
        print(f"{e}")
        
get_weather_data()

# Creating SQL database

with sqlite3.connect("weather.db") as conn:
    
    cursor = conn.cursor()
    cursor.execute("PRAGMA foreign_keys = ON;")
    
    try:
        
        cursor.execute("""
                        CREATE TABLE IF NOT EXISTS regions (
                        region_id INTEGER PRIMARY KEY,
                        region_name TEXT NOT NULL UNIQUE
                        )
                    """)     
        
        cursor.execute("""
                        CREATE TABLE IF NOT EXISTS countries (
                        country_id INTEGER PRIMARY KEY,
                        country_name TEXT NOT NULL UNIQUE,
                        region_id INTEGER,
                        FOREIGN KEY (region_id) REFERENCES regions (region_id)
                        )
                    """)
            
        cursor.execute("""
                        CREATE TABLE IF NOT EXISTS weather (
                        weather_outlook_id INTEGER PRIMARY KEY,
                        weather_outlook_name TEXT NOT NULL UNIQUE
                        )
                    """)
            
        cursor.execute("""
                        CREATE TABLE IF NOT EXISTS africa (
                        city_id INTEGER PRIMARY KEY,
                        city_name TEXT NOT NULL UNIQUE,
                        country_name TEXT,
                        temperature FLOAT,
                        weather_full TEXT,
                        windspeed FLOAT,
                        is_capital TEXT,
                        time_scraped TEXT,
                        weather_outlook TEXT,
                        weather_condition TEXT,
                        region_name TEXT,
                        region_id INTEGER NOT NULL,
                        country_id INTEGER NOT NULL,
                        weather_outlook_id INTEGER NOT NULL,
                        
                        FOREIGN KEY (country_id) REFERENCES countries (country_id),
                        FOREIGN KEY (weather_outlook_id) REFERENCES weather (weather_outlook_id),
                        FOREIGN KEY (region_id) REFERENCES regions (region_id)
                        )
                    """)
        cursor.execute("""
                        CREATE TABLE IF NOT EXISTS asia (
                        city_id INTEGER PRIMARY KEY,
                        city_name TEXT NOT NULL UNIQUE,
                        country_name TEXT,
                        temperature FLOAT,
                        weather_full TEXT,
                        windspeed FLOAT,
                        is_capital TEXT,
                        time_scraped TEXT,
                        weather_outlook TEXT,
                        weather_condition TEXT,
                        region_name TEXT,
                        region_id INTEGER NOT NULL,
                        country_id INTEGER NOT NULL,
                        weather_outlook_id INTEGER NOT NULL,
                        
                        FOREIGN KEY (country_id) REFERENCES countries (country_id),
                        FOREIGN KEY (weather_outlook_id) REFERENCES weather (weather_outlook_id),
                        FOREIGN KEY (region_id) REFERENCES regions (region_id)
                        )
                    """)
        cursor.execute("""
                        CREATE TABLE IF NOT EXISTS pacific (
                        city_id INTEGER PRIMARY KEY,
                        city_name TEXT NOT NULL UNIQUE,
                        country_name TEXT,
                        temperature FLOAT,
                        weather_full TEXT,
                        windspeed FLOAT,
                        is_capital TEXT,
                        time_scraped TEXT,
                        weather_outlook TEXT,
                        weather_condition TEXT,
                        region_name TEXT,
                        region_id INTEGER NOT NULL,
                        country_id INTEGER NOT NULL,
                        weather_outlook_id INTEGER NOT NULL,
                        
                        FOREIGN KEY (country_id) REFERENCES countries (country_id),
                        FOREIGN KEY (weather_outlook_id) REFERENCES weather (weather_outlook_id),
                        FOREIGN KEY (region_id) REFERENCES regions (region_id)
                        )
                    """)
        cursor.execute("""
                        CREATE TABLE IF NOT EXISTS north_america (
                        city_id INTEGER PRIMARY KEY,
                        city_name TEXT NOT NULL UNIQUE,
                        country_name TEXT,
                        temperature FLOAT,
                        weather_full TEXT,
                        windspeed FLOAT,
                        is_capital TEXT,
                        time_scraped TEXT,
                        weather_outlook TEXT,
                        weather_condition TEXT,
                        region_name TEXT,
                        region_id INTEGER NOT NULL,
                        country_id INTEGER NOT NULL,
                        weather_outlook_id INTEGER NOT NULL,
                        
                        FOREIGN KEY (country_id) REFERENCES countries (country_id),
                        FOREIGN KEY (weather_outlook_id) REFERENCES weather (weather_outlook_id),
                        FOREIGN KEY (region_id) REFERENCES regions (region_id)
                        )
                    """)
        cursor.execute("""
                        CREATE TABLE IF NOT EXISTS south_america (
                        city_id INTEGER PRIMARY KEY,
                        city_name TEXT NOT NULL UNIQUE,
                        country_name TEXT,
                        temperature FLOAT,
                        weather_full TEXT,
                        windspeed FLOAT,
                        is_capital TEXT,
                        time_scraped TEXT,
                        weather_outlook TEXT,
                        weather_condition TEXT,
                        region_name TEXT,
                        region_id INTEGER NOT NULL,
                        country_id INTEGER NOT NULL,
                        weather_outlook_id INTEGER NOT NULL,
                        
                        FOREIGN KEY (country_id) REFERENCES countries (country_id),
                        FOREIGN KEY (weather_outlook_id) REFERENCES weather (weather_outlook_id),
                        FOREIGN KEY (region_id) REFERENCES regions (region_id)
                        )
                    """)
        cursor.execute("""
                        CREATE TABLE IF NOT EXISTS europe (
                        city_id INTEGER PRIMARY KEY,
                        city_name TEXT NOT NULL UNIQUE,
                        country_name TEXT,
                        temperature FLOAT,
                        weather_full TEXT,
                        windspeed FLOAT,
                        is_capital TEXT,
                        time_scraped TEXT,
                        weather_outlook TEXT,
                        weather_condition TEXT,
                        region_name TEXT,
                        region_id INTEGER NOT NULL,
                        country_id INTEGER NOT NULL,
                        weather_outlook_id INTEGER NOT NULL,
                        
                        FOREIGN KEY (country_id) REFERENCES countries (country_id),
                        FOREIGN KEY (weather_outlook_id) REFERENCES weather (weather_outlook_id),
                        FOREIGN KEY (region_id) REFERENCES regions (region_id)
                        )
                    """)
        
        cursor.execute("""
                        CREATE TABLE IF NOT EXISTS cities_all (
                        city_id INTEGER PRIMARY KEY,
                        city_name TEXT NOT NULL UNIQUE,
                        country_name TEXT,
                        temperature FLOAT,
                        weather_full TEXT,
                        windspeed FLOAT,
                        is_capital TEXT,
                        time_scraped TEXT,
                        weather_outlook TEXT,
                        weather_condition TEXT,
                        region_name TEXT,
                        region_id INTEGER NOT NULL,
                        country_id INTEGER NOT NULL,
                        weather_outlook_id INTEGER NOT NULL,
                        
                        FOREIGN KEY (country_id) REFERENCES countries (country_id),
                        FOREIGN KEY (weather_outlook_id) REFERENCES weather (weather_outlook_id),
                        FOREIGN KEY (region_id) REFERENCES regions (region_id)
                        )
                    """)
                    
        def add_region(cursor, name):
            try:
                cursor.execute("INSERT INTO regions (region_name) VALUES (?)", (name,))
            except sqlite3.IntegrityError:
                print(f"{name} is already in the database.")
                
        def add_country(cursor, name, region_name):
            try:
                cursor.execute("SELECT region_id FROM regions WHERE region_name = ?", (region_name,))
                results = cursor.fetchall()
                if len(results) > 0:
                    region_id = results[0][0]
                else:
                    print(f"There was no region named {region_name}.")
                    return
                cursor.execute("INSERT INTO countries (country_name, region_id) VALUES (?,?)", (name, region_id))
            except sqlite3.IntegrityError:
                print(f"{name} is already in the database.")
                
        def add_weather(cursor, name):
            try:
                cursor.execute("INSERT INTO weather (weather_outlook_name) VALUES (?)", (name,))
            except sqlite3.IntegrityError:
                print(f"{name} is already in the database.")
                
        def add_city(cursor, city_name, country_name, temperature, weather, windspeed, is_capital, time_scraped, weather_outlook, weather_condition, region_name):
            try:
                cursor.execute("SELECT city_name FROM cities_all WHERE city_name = ?", (city_name,))
                results = cursor.fetchall()
                if len(results) == 0:
                    cursor.execute("SELECT country_id FROM countries WHERE country_name = ?", (country_name,)) 
                    results = cursor.fetchall()
                    if len(results) > 0:
                        country_id = results[0][0]
                    else:
                        print(f"There was no country named {country_name}.")
                        return
                    cursor.execute("SELECT weather_outlook_id FROM weather WHERE weather_outlook_name = ?", (weather_outlook,)) 
                    results = cursor.fetchall()
                    if len(results) > 0:
                        weather_id = results[0][0]
                    else:
                        print(f"There was no weather named {weather_outlook}.")
                        return
                    cursor.execute("SELECT region_id FROM regions WHERE region_name = ?", (region_name,)) 
                    results = cursor.fetchall()
                    if len(results) > 0:
                        region_id = results[0][0]
                    else:
                        print(f"There was no region named {region_name}.")
                        return
                    cursor.execute("INSERT INTO cities_all (city_name, country_name, temperature, weather_full, windspeed, is_capital, time_scraped, weather_outlook, weather_condition, region_name, country_id, weather_outlook_id, region_id) VALUES (?,?,?,?,?,?,?,?,?,?,?,?,?)", (city_name, country_name, temperature, weather, windspeed, is_capital, time_scraped, weather_outlook, weather_condition, region_name, country_id, weather_id, region_id))
                else:
                    print("Duplicate record found.")
                    return
            except sqlite3.IntegrityError:
                print(f"{city_name} is already in the database.")
        
        # Populating the region table
        add_region(cursor, 'Africa')
        add_region(cursor, 'North America')
        add_region(cursor, 'South America')
        add_region(cursor, 'Asia')
        add_region(cursor, 'Australia/Pacific')
        add_region(cursor, 'Europe')
        add_region(cursor, 'Worldwide')
    
        # Loading in csvs created earlier
        africa_data = pd.read_csv('weather-africa.csv')
        samerica_data = pd.read_csv('weather-samerica.csv')
        namerica_data = pd.read_csv('weather-namerica.csv')
        asia_data = pd.read_csv('weather-asia.csv')
        australasia_data = pd.read_csv('weather-australasia.csv')
        europe_data = pd.read_csv('weather-europe.csv')
        worldwide_data = pd.read_csv('weather-worldwide.csv')
        
        # Creating aggregate dataset consisting of all data combined
    
        df_add_data = pd.concat([africa_data, namerica_data, samerica_data, asia_data, australasia_data, europe_data, worldwide_data], ignore_index=True)

        # Populating the "countries" table 
        common_countries = df_add_data[["country_name", "region_name"]].drop_duplicates().reset_index(drop=True)
        for i in range(len(common_countries)):
            add_country(cursor, common_countries.iloc[i, 0],common_countries.iloc[i, 1] )
        
        # Populating the "weather" table
        common_weather = df_add_data['weather_outlook'].drop_duplicates().reset_index(drop=True)
        for i in range(len(common_weather)):
            add_weather(cursor, common_weather.iloc[i])

        # Adding all csvs to database schema as per Airhub instructions
        africa_data.to_sql(name='africa', con=conn, if_exists='replace', index = False)
        namerica_data.to_sql(name='north_america', con=conn, if_exists='replace', index = False)
        samerica_data.to_sql(name='south_america', con=conn, if_exists='replace', index = False)
        asia_data.to_sql(name='asia', con=conn, if_exists='replace', index = False)
        australasia_data.to_sql(name='pacific', con=conn, if_exists='replace', index = False)
        europe_data.to_sql(name='europe', con=conn, if_exists='replace', index = False)
        worldwide_data.to_sql(name='worldwide', con=conn, if_exists='replace', index = False)
        
        # Populating "cities_all" table
        for i in range(len(df_add_data)):
            add_city(cursor, df_add_data.iloc[i]["city_name"], df_add_data.iloc[i]["country_name"], df_add_data.iloc[i]["temperature"], df_add_data.iloc[i]["weather"], df_add_data.iloc[i]["windspeed"], df_add_data.iloc[i]["is_capital"], df_add_data.iloc[i]['time_scraped'], df_add_data.iloc[i]['weather_outlook'], df_add_data.iloc[i]['weather_condition'], df_add_data.iloc[i]['region_name'])   
        
        # Just a test to ensure everything is functioning properly
        cursor.execute("SELECT p.city_name FROM cities_all p INNER JOIN countries c ON p.country_id=c.country_id WHERE c.country_name = 'USA'")
        result = cursor.fetchall()
        print("\nCities in the United States:")
        for row in result:
            print(row[0])

    except sqlite3.IntegrityError:
        print(f"Something went wrong.")  

conn.commit()
conn.close()  