import sqlite3
import streamlit as st  
import pandas as pd     # Used to work with tabular data     # Helps generate random numbers
import plotly.express as px

with sqlite3.connect("weather.db") as conn:
    cursor = conn.cursor()
    
    # Pulling region information for filtering
    query = ("""SELECT * FROM regions""")
    df_regions = pd.read_sql_query(query, conn)
    
    # Header
    st.title("CTD Capstone - Realtime Weather Dashboard")
    
    # Top Level filter
    st.sidebar.header('Region Filter')  # Sidebar title
    selected_region = st.sidebar.selectbox('Select Region', pd.unique(df_regions['region_name']))
    
    # Obtaining region_id based on 'selected_region' from user input
    query = """
        SELECT region_id
        FROM regions
        WHERE region_name = ?
        """
    cursor.execute(query, (selected_region,))
    results = cursor.fetchall()
    if len(results) > 0:
        region_id = results[0][0]
   
    # All region specific information starts here
    st.title(f"Region: {selected_region}")  # Big title for the dashboard
    
    # Displaying number of cities included and average temperature for the selected region
    a, b = st.columns(2)
    query = ("""SELECT COUNT(city_name) FROM cities_all WHERE region_id = ?""")
    cursor.execute(query, (region_id,))
    number_of_cities = cursor.fetchall()[0][0]
    a.metric("Number of Cities Included:", f"{number_of_cities}")
    query = ("""SELECT AVG(temperature) FROM cities_all WHERE region_id = ?""")
    cursor.execute(query, (region_id,))
    avg_temp = cursor.fetchall()[0][0]
    b.metric("Average Temperature:", f"{round(avg_temp, 1)} °F")
    
    # Displaying most common weather_outlook and weather_condition for the selected region
    c, d = st.columns(2)
    query = ("""SELECT COUNT(city_name) as count, weather_outlook FROM cities_all WHERE region_id = ? GROUP BY weather_outlook ORDER BY count DESC LIMIT 1""")
    cursor.execute(query, (region_id,))
    result = cursor.fetchall()
    result1 = result[0][1]
    result2 = result[0][0]
    c.metric("Most Common Weather Pattern:", f"{result1}", f"{result2} countries total!")
    query = ("""SELECT COUNT(city_name) as count, weather_condition FROM cities_all WHERE region_id = ? GROUP BY weather_condition ORDER BY count DESC LIMIT 1""")
    cursor.execute(query, (region_id,))
    result = cursor.fetchall()
    result1 = result[0][1]
    result2 = result[0][0]
    d.metric("Most Common Weather Condition:", f"{result1}", f"{result2} countries total!")
    
    # Obtaining all country names for the selected region for the selectbox below
    query = ("""SELECT country_name FROM countries WHERE region_id = ? ORDER BY country_name ASC""")
    cursor.execute(query, (region_id,))
    results = cursor.fetchall()
    df_country_names= pd.DataFrame(results, columns=['country_name'])
    
    # All information this point onward is country specific
    selected_country = st.selectbox('Select Country', pd.unique(df_country_names['country_name']))
    
    # Obtaining country_id for the selected country
    query = ("""SELECT country_id FROM countries WHERE country_name = ?""")
    cursor.execute(query, (selected_country,))
    country_id = cursor.fetchall()[0][0]
    
    # Plotting temperature by city for each city in the selected country
    query = """ 
        SELECT
        city_name,
        temperature
        FROM cities_all c
        WHERE country_id = ?;
        """
    cursor.execute(query, (country_id,))
    result = cursor.fetchall()
    df_temp= pd.DataFrame(result, columns=['City', 'Temperature (°F)'])
            
    st.scatter_chart(df_temp, x="Temperature (°F)", y="City", color="Temperature (°F)")
    
    # Creating bar chart showing windspeed for each city in the selected country
    query = """ 
        SELECT
        city_name,
        windspeed
        FROM cities_all
        WHERE country_id = ?
        """
        
    cursor.execute(query, (country_id,))
    result = cursor.fetchall()
    df_wind = pd.DataFrame(result, columns=['City', 'Wind Speed (mph)'])
        
    st.bar_chart(df_wind, x="City", y="Wind Speed (mph)", color="Wind Speed (mph)")
    
conn.commit()
conn.close()  
    
  
