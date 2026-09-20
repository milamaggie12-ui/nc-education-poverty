{\rtf1\ansi\ansicpg1252\cocoartf2870
\cocoatextscaling0\cocoaplatform0{\fonttbl\f0\fswiss\fcharset0 Helvetica;}
{\colortbl;\red255\green255\blue255;}
{\*\expandedcolortbl;;}
\margl1440\margr1440\vieww11520\viewh8400\viewkind0
\pard\tx720\tx1440\tx2160\tx2880\tx3600\tx4320\tx5040\tx5760\tx6480\tx7200\tx7920\tx8640\pardirnatural\partightenfactor0

\f0\fs24 \cf0 IMPORTANT: Read these instructions before building any choropleth map.\
The NC Poverty Dashboard experienced a prolonged deployment failure on\
Streamlit Cloud caused by three choropleth configuration issues. Apply\
all three fixes from the start \'97 do not wait for the map to fail.\
\
\uc0\u9552 \u9552 \u9552 \u9552 \u9552 \u9552 \u9552 \u9552 \u9552 \u9552 \u9552 \u9552 \u9552 \u9552 \u9552 \u9552 \u9552 \u9552 \u9552 \u9552 \u9552 \u9552 \u9552 \u9552 \u9552 \u9552 \u9552 \u9552 \u9552 \u9552 \u9552 \u9552 \u9552 \u9552 \u9552 \u9552 \u9552 \u9552 \u9552 \u9552 \u9552 \u9552 \u9552 \u9552 \u9552 \u9552 \u9552 \u9552 \u9552 \u9552 \u9552 \u9552 \u9552 \u9552 \u9552 \u9552 \u9552 \u9552 \u9552 \u9552 \u9552 \u9552 \u9552 \u9552 \u9552 \u9552 \
CHOROPLETH MAP \'97 REQUIRED CONFIGURATION FOR STREAMLIT CLOUD\
\uc0\u9552 \u9552 \u9552 \u9552 \u9552 \u9552 \u9552 \u9552 \u9552 \u9552 \u9552 \u9552 \u9552 \u9552 \u9552 \u9552 \u9552 \u9552 \u9552 \u9552 \u9552 \u9552 \u9552 \u9552 \u9552 \u9552 \u9552 \u9552 \u9552 \u9552 \u9552 \u9552 \u9552 \u9552 \u9552 \u9552 \u9552 \u9552 \u9552 \u9552 \u9552 \u9552 \u9552 \u9552 \u9552 \u9552 \u9552 \u9552 \u9552 \u9552 \u9552 \u9552 \u9552 \u9552 \u9552 \u9552 \u9552 \u9552 \u9552 \u9552 \u9552 \u9552 \u9552 \u9552 \u9552 \u9552 \
\
ISSUE 1 \'97 Plotly version mismatch\
Streamlit Cloud installs the latest Plotly by default. Plotly 7.x\
introduced breaking changes to choropleth rendering. Pin Plotly\
to 6.9.0 in requirements.txt:\
\
    plotly==6.9.0\
\
Never leave plotly unpinned in requirements.txt for this project.\
\
\uc0\u9472 \u9472 \u9472 \u9472 \u9472 \u9472 \u9472 \u9472 \u9472 \u9472 \u9472 \u9472 \u9472 \u9472 \u9472 \u9472 \u9472 \u9472 \u9472 \u9472 \u9472 \u9472 \u9472 \u9472 \u9472 \u9472 \u9472 \u9472 \u9472 \u9472 \u9472 \u9472 \u9472 \u9472 \u9472 \u9472 \u9472 \u9472 \u9472 \u9472 \u9472 \u9472 \u9472 \u9472 \u9472 \u9472 \u9472 \u9472 \u9472 \u9472 \u9472 \u9472 \u9472 \u9472 \u9472 \u9472 \u9472 \u9472 \u9472 \u9472 \u9472 \u9472 \u9472 \u9472 \u9472 \u9472 \
\
ISSUE 2 \'97 External GeoJSON URL fails on Streamlit Cloud\
Never pass a URL string to the geojson parameter:\
\
    # WRONG \'97 fails on Streamlit Cloud\
    geojson="https://raw.githubusercontent.com/plotly/datasets/master/geojson-counties-fips.json"\
\
Always load the GeoJSON from a local file. The file counties.geojson\
is already in the data/ folder of this project (copied from the\
nc-poverty-dashboard project). Load it with a cached function defined\
once in data_loader.py and imported by every page that needs it:\
\
    import json\
    import os\
    import urllib.request\
    import streamlit as st\
\
    def ensure_geojson():\
        """Download GeoJSON if not present \'97 handles Streamlit Cloud first boot."""\
        path = "data/counties.geojson"\
        url  = ("https://raw.githubusercontent.com/plotly/"\
                "datasets/master/geojson-counties-fips.json")\
        if not os.path.exists(path):\
            st.info("Downloading county map data \'97 first load only...")\
            os.makedirs("data", exist_ok=True)\
            urllib.request.urlretrieve(url, path)\
\
    @st.cache_data\
    def load_geojson():\
        ensure_geojson()\
        with open("data/counties.geojson") as f:\
            return json.load(f)\
\
Import and call this in every page file that renders a choropleth:\
\
    from data_loader import load_geojson\
    counties_geojson = load_geojson()\
\
\uc0\u9472 \u9472 \u9472 \u9472 \u9472 \u9472 \u9472 \u9472 \u9472 \u9472 \u9472 \u9472 \u9472 \u9472 \u9472 \u9472 \u9472 \u9472 \u9472 \u9472 \u9472 \u9472 \u9472 \u9472 \u9472 \u9472 \u9472 \u9472 \u9472 \u9472 \u9472 \u9472 \u9472 \u9472 \u9472 \u9472 \u9472 \u9472 \u9472 \u9472 \u9472 \u9472 \u9472 \u9472 \u9472 \u9472 \u9472 \u9472 \u9472 \u9472 \u9472 \u9472 \u9472 \u9472 \u9472 \u9472 \u9472 \u9472 \u9472 \u9472 \u9472 \u9472 \u9472 \u9472 \u9472 \u9472 \
\
ISSUE 3 \'97 scope="usa" reintroduces CDN dependency\
The scope="usa" parameter in px.choropleth() tells Plotly to load\
its built-in USA basemap from the CDN, which overrides the local\
GeoJSON and causes a blank map on Streamlit Cloud.\
\
Never use scope="usa" when passing a local GeoJSON object.\
\
    # WRONG \'97 blank map on Streamlit Cloud\
    fig = px.choropleth(\
        df,\
        geojson=counties_geojson,\
        locations="fips",\
        featureidkey="id",\
        color="grad_rate",\
        scope="usa",             \uc0\u8592  REMOVE THIS\
    )\
\
    # CORRECT\
    fig = px.choropleth(\
        df,\
        geojson=counties_geojson,\
        locations="fips",\
        featureidkey="id",\
        color="grad_rate",\
        color_continuous_scale="Blues",\
        hover_name="county_clean",\
        hover_data=\{...\},\
        labels=\{...\},\
    )\
\
    fig.update_geos(\
        fitbounds="locations",   # zooms to NC automatically\
        visible=False,           # hides base map and borders\
    )\
\
    fig.update_layout(\
        height=600,\
        margin=\{"r": 0, "t": 40, "l": 0, "b": 0\},\
        title_x=0.5,\
    )\
\
    st.plotly_chart(fig, width="stretch")\
\
\uc0\u9472 \u9472 \u9472 \u9472 \u9472 \u9472 \u9472 \u9472 \u9472 \u9472 \u9472 \u9472 \u9472 \u9472 \u9472 \u9472 \u9472 \u9472 \u9472 \u9472 \u9472 \u9472 \u9472 \u9472 \u9472 \u9472 \u9472 \u9472 \u9472 \u9472 \u9472 \u9472 \u9472 \u9472 \u9472 \u9472 \u9472 \u9472 \u9472 \u9472 \u9472 \u9472 \u9472 \u9472 \u9472 \u9472 \u9472 \u9472 \u9472 \u9472 \u9472 \u9472 \u9472 \u9472 \u9472 \u9472 \u9472 \u9472 \u9472 \u9472 \u9472 \u9472 \u9472 \u9472 \u9472 \u9472 \
\
ISSUE 4 \'97 featureidkey must match GeoJSON structure\
The counties.geojson file stores the FIPS code as the top-level\
id field of each feature (e.g. "37001"), not inside properties.\
Always use:\
\
    featureidkey="id"\
\
Never use featureidkey="properties.FIPS" or featureidkey="properties.GEO_ID"\
with this GeoJSON file \'97 those fields do not exist or do not match\
the locations column values.\
\
\uc0\u9472 \u9472 \u9472 \u9472 \u9472 \u9472 \u9472 \u9472 \u9472 \u9472 \u9472 \u9472 \u9472 \u9472 \u9472 \u9472 \u9472 \u9472 \u9472 \u9472 \u9472 \u9472 \u9472 \u9472 \u9472 \u9472 \u9472 \u9472 \u9472 \u9472 \u9472 \u9472 \u9472 \u9472 \u9472 \u9472 \u9472 \u9472 \u9472 \u9472 \u9472 \u9472 \u9472 \u9472 \u9472 \u9472 \u9472 \u9472 \u9472 \u9472 \u9472 \u9472 \u9472 \u9472 \u9472 \u9472 \u9472 \u9472 \u9472 \u9472 \u9472 \u9472 \u9472 \u9472 \u9472 \u9472 \
\
CHECKLIST \'97 verify before every push to GitHub\
\
Before committing any file that contains a choropleth map, confirm:\
\
[ ] requirements.txt contains plotly==6.9.0\
[ ] geojson parameter is counties_geojson (local object), not a URL\
[ ] featureidkey="id" is present in every px.choropleth() call\
[ ] scope="usa" does not appear anywhere in any choropleth call\
[ ] load_geojson() is imported from data_loader.py, not redefined\
[ ] st.plotly_chart(fig, width="stretch") not use_container_width=True\
[ ] counties.geojson exists in data/ folder and is committed to GitHub\
\
\uc0\u9552 \u9552 \u9552 \u9552 \u9552 \u9552 \u9552 \u9552 \u9552 \u9552 \u9552 \u9552 \u9552 \u9552 \u9552 \u9552 \u9552 \u9552 \u9552 \u9552 \u9552 \u9552 \u9552 \u9552 \u9552 \u9552 \u9552 \u9552 \u9552 \u9552 \u9552 \u9552 \u9552 \u9552 \u9552 \u9552 \u9552 \u9552 \u9552 \u9552 \u9552 \u9552 \u9552 \u9552 \u9552 \u9552 \u9552 \u9552 \u9552 \u9552 \u9552 \u9552 \u9552 \u9552 \u9552 \u9552 \u9552 \u9552 \u9552 \u9552 \u9552 \u9552 \u9552 \u9552 \u9552 \u9552 }