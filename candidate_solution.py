# candidate_solution.py
import sqlite3
import os
from fastapi import FastAPI, HTTPException
from typing import List, Optional
import uvicorn
import requests
import random

# --- Constants ---
DB_NAME = "pokemon_assessment.db"


# --- Database Connection ---
def connect_db() -> Optional[sqlite3.Connection]:
    """
    Task 1: Connect to the SQLite database.
    Implement the connection logic and return the connection object.
    Return None if connection fails.
    """
    if not os.path.exists(DB_NAME):
        print(f"Error: Database file '{DB_NAME}' not found.")
        return None

    connection = None
    try:
        # --- Implement Here ---

        connection = sqlite3.connect(DB_NAME)
        
        # --- End Implementation ---

    except sqlite3.Error as e:
        print(f"Database connection error: {e}")
        return None

    return connection


# --- Data Cleaning ---
def clean_database(conn: sqlite3.Connection):
    """
    Task 2: Clean up the database using the provided connection object.
    Implement logic to:
    - Remove duplicate entries in tables (pokemon, types, abilities, trainers).
      Choose a consistent strategy (e.g., keep the first encountered/lowest ID).
    - Correct known misspellings (e.g., 'Pikuchu' -> 'Pikachu', 'gras' -> 'Grass', etc.).
    - Standardize casing (e.g., 'fire' -> 'Fire' or all lowercase for names/types/abilities).
    """
    if not conn:
        print("Error: Invalid database connection provided for cleaning.")
        return

    cursor = conn.cursor()
    print("Starting database cleaning...")

    try:
        # --- Implement Here ---
        
        cursor.execute("""
            UPDATE pokemon
            SET name = 'Pikachu'
            WHERE name = 'Pikuchu'
        """)
        cursor.execute("""
            UPDATE pokemon
            SET name = 'Charmander'
            WHERE name = 'Charmanderr'

        """)
        cursor.execute("""
            UPDATE pokemon
            SET name = 'Bulbasaur'
            WHERE name = 'Bulbasuar'

        """)
        
        cursor.execute("""
            UPDATE abilities
            SET name = 'Gust'
            WHERE name = 'Guts'
        """)

        cursor.execute("""
            UPDATE types
            SET name = 'Grass'
            WHERE name = 'gras'
        """)

        cursor.execute("""
            DELETE FROM abilities
            WHERE name = "Remove this ability"
        """)

        # Remove Redundant Data
        # I am creating a list of incorrect values so that we can handle 
        # it dynamically by adding more incorrect values as the DB grows.

        delete_query = "DELETE FROM types WHERE name = ?"

        incorrect_values = [
                            '???',
                            '---',
                            '',
                        ]
        
        for value in incorrect_values:
            cursor.execute(delete_query, (value,))
        

        # I am creating a list of all tables in DB. This will help to 
        # dynamically add/remove more tables that will require a case 
        # and duplicate cleanup

        table_list =[
            'abilities',
            'pokemon',
            'trainers',
            'types'
        ]

        for table in table_list:

            cursor.execute(f"SELECT * FROM {table}")
            table_data = cursor.fetchall()

            case_update_query = f"UPDATE {table} SET name = ? WHERE id = ?"

            for data in table_data:
                cursor.execute(case_update_query, (data[1].title(), data[0]))

            
            cursor.execute(f"""
                DELETE FROM {table}
                WHERE rowid NOT IN (
                    SELECT MIN(rowid)
                    FROM {table}
                    GROUP BY name)
                """)

        # --- End Implementation ---
        conn.commit()
        print("Database cleaning finished and changes committed.")

    except sqlite3.Error as e:
        print(f"An error occurred during database cleaning: {e}")
        conn.rollback()  # Roll back changes on error


# --- FastAPI Application ---
def create_fastapi_app() -> FastAPI:
    """
    FastAPI application instance.
    Define the FastAPI app and include all the required endpoints below.
    """
    print("Creating FastAPI app and defining endpoints...")
    app = FastAPI(title="Pokemon Assessment API")

    # --- Define Endpoints Here ---
    @app.get("/")
    def read_root():
        """
        Task 3: Basic root response message
        Return a simple JSON response object that contains a `message` key with any corresponding value.
        """
        # --- Implement here ---
        return {"message": "Welcome to your Pokedex"}
        # --- End Implementation ---

    @app.get("/pokemon/ability/{ability_name}", response_model=List[str])
    def get_pokemon_by_ability(ability_name: str):
        """
        Task 4: Retrieve all Pok�mon names with a specific ability.
        Query the cleaned database. Handle cases where the ability doesn't exist.
        """
        # --- Implement here ---
        conn = connect_db()
        if not conn:
            raise HTTPException(status_code=400, detail="Error connecting to DB")
        cursor = conn.cursor()

        try:
            ability_query = """SELECT pokemon.name
                        FROM trainer_pokemon_abilities
                        LEFT JOIN abilities ON trainer_pokemon_abilities.ability_id = abilities.id
                        LEFT JOIN pokemon ON trainer_pokemon_abilities.pokemon_id = pokemon.id
                        WHERE abilities.name = ?"""

            cursor.execute(ability_query,(ability_name,))

            results = cursor.fetchall()

            pokemon_list =[]
            for result in results:
               pokemon_list.append(result[0])

            if not pokemon_list:
                raise HTTPException(status_code=404, detail="Ability not found or no Pokemon with this ability")
            
            return pokemon_list
            
        except sqlite3.Error as e:
            raise HTTPException(status_code=400, detail="An error occurred during data retrieval")
           
        # --- End Implementation ---

    @app.get("/pokemon/type/{type_name}", response_model=List[str])
    def get_pokemon_by_type(type_name: str):
        """
        Task 5: Retrieve all Pok�mon names of a specific type (considers type1 and type2).
        Query the cleaned database. Handle cases where the type doesn't exist.
        """
        # --- Implement here ---
        conn = connect_db()
        if not conn:
            raise HTTPException(status_code=400, detail="Error connecting to DB")
        cursor = conn.cursor()

        try:
            type_query = """SELECT pokemon.name
                        FROM pokemon
                        JOIN types ON (pokemon.type1_id = types.id OR pokemon.type2_id = types.id)
                        WHERE types.name = ?"""
            
            cursor.execute(type_query,(type_name,))

            type_results = cursor.fetchall()

            pokemon_list =[]
            for result in type_results:
                pokemon_list.append(result[0])

            if not pokemon_list:
                raise HTTPException(status_code=404, detail="Type not found or no Pokemon of this Type found")
            
            return pokemon_list
        
        except sqlite3.Error as e:
            raise HTTPException(status_code=400, detail="An error occurred during data retrieval")
        # --- End Implementation ---

    @app.get("/trainers/pokemon/{pokemon_name}", response_model=List[str])
    def get_trainers_by_pokemon(pokemon_name: str):
        """
        Task 6: Retrieve all trainer names who have a specific Pok�mon.
        Query the cleaned database. Handle cases where the Pok�mon doesn't exist or has no trainer.
        """
        # --- Implement here ---
        conn = connect_db()
        if not conn:
            raise HTTPException(status_code=400, detail="Error connecting to DB")
        cursor = conn.cursor()

        try:
            trainer_query = """SELECT trainers.name
                        FROM trainer_pokemon_abilities
                        LEFT JOIN trainers ON trainer_pokemon_abilities.trainer_id = trainers.id
                        LEFT JOIN pokemon ON trainer_pokemon_abilities.pokemon_id = pokemon.id
                        WHERE pokemon.name = ?"""
            
            cursor.execute(trainer_query,(pokemon_name,))

            trainer_results = cursor.fetchall()
            trainer_list =[]
            for result in trainer_results:
                trainer_list.append(result[0])

            if not trainer_list:
                raise HTTPException(status_code=404, detail="Pokemon or Trainer doesn't exist")
            
            for i in range(len(trainer_list)):
                if trainer_list[i] is None:
                    trainer_list[i] = "Unknown Trainer"

            print(trainer_list)
            return trainer_list
        
        except sqlite3.Error as e:
            raise HTTPException(status_code=400, detail="An error occurred during data retrieval")
        # --- End Implementation ---

    @app.get("/abilities/pokemon/{pokemon_name}", response_model=List[str])
    def get_abilities_by_pokemon(pokemon_name: str):
        """
        Task 7: Retrieve all ability names of a specific Pok�mon.
        Query the cleaned database. Handle cases where the Pok�mon doesn't exist.
        """
        # --- Implement here ---
        conn = connect_db()
        if not conn:
            raise HTTPException(status_code=400, detail="Error connecting to DB")
        cursor = conn.cursor()

        try:

            ability_query = """SELECT DISTINCT abilities.name
                        FROM trainer_pokemon_abilities
                        LEFT JOIN abilities ON trainer_pokemon_abilities.ability_id = abilities.id
                        LEFT JOIN pokemon ON trainer_pokemon_abilities.pokemon_id = pokemon.id
                        WHERE pokemon.name = ?"""
            
            cursor.execute(ability_query,(pokemon_name,))

            ability_results = cursor.fetchall()
        
            ability_list =[]
            for result in ability_results:
                print(result)
                ability_list.append(result[0])

            if not ability_list:
                raise HTTPException(status_code=404, detail="Pokemon or Abilities doesn't exist")
            
            return ability_list
        
        except sqlite3.Error as e:
            raise HTTPException(status_code=400, detail=f"An error occurred during data retrieval")
        # --- End Implementation ---

    # --- Implement Task 8 here ---
    @app.post("/pokemon")
    def add_pokemon(pokemon_name: str):
           
        conn = connect_db()
        if not conn:
            raise HTTPException(status_code=400, detail="Error connecting to DB")
        cursor = conn.cursor()

        try:
            response = requests.get(f"https://pokeapi.co/api/v2/pokemon/{pokemon_name}")
            if response.status_code == 200:
                pokemon_data = response.json()
                cursor.execute("SELECT pokemon.id FROM pokemon WHERE name = ?",(pokemon_name.title(),))
                existing_pokemon = cursor.fetchone()

                if existing_pokemon:
                    pokemon_id = existing_pokemon[0]

                else:
                    type1_id = None
                    type2_id = None 

                    for type in pokemon_data["types"]:
                        cursor.execute("SELECT types.id FROM types WHERE name = ?",(type["type"]["name"],))
                        type_results = cursor.fetchone()
                    
                        if type1_id == None:
                            type1_id = type_results[0]
                        elif type1_id != type_results[0]:
                            type2_id = type_results[0]
                        else:
                            break

                    pokemon_insert_query = """ INSERT INTO pokemon
                                       (name,type1_id,type2_id)
                                       VALUES (?,?,?)"""
                    
                    cursor.execute(pokemon_insert_query,(pokemon_name.title(),type1_id,type2_id))
                    pokemon_id = cursor.lastrowid
                    conn.commit()

                for ability in pokemon_data['abilities']:
                    if ability["is_hidden"] == False:
                        
                        new_ability = ability["ability"]["name"].replace("-", " ").title()
                        cursor.execute("SELECT abilities.id FROM abilities WHERE name = ?",(new_ability,))
                        existing_abilities = cursor.fetchone()

                        if existing_abilities:
                            ability_id = existing_abilities[0]
                        else:
                            ability_insert_query = "INSERT INTO abilities (name) VALUES (?)"
                            cursor.execute(ability_insert_query,(new_ability,))
                            ability_id = cursor.lastrowid
                            conn.commit()

                tra_insert_query =""" INSERT INTO trainer_pokemon_abilities
                                       (pokemon_id,trainer_id,ability_id)
                                       VALUES (?,?,?)"""
                
                random_trainer = random.randint(1,6)

                cursor.execute(tra_insert_query,(pokemon_id,random_trainer,ability_id))
                tra_id = cursor.lastrowid
                conn.commit()

                return tra_id

            else:
                raise HTTPException(status_code=404, detail=f"Pokemon does not exist")
                return None


        except sqlite3.Error as e:
            raise HTTPException(status_code=400, detail=f"An error occurred during Database Operations")
            
        except requests.exceptions.RequestException as e:
            raise HTTPException(status_code=400, detail=f"An error occurred while processing the request, {e}")
            

        
    # --- End Implementation ---

    print("FastAPI app created successfully.")
    return app


# --- Main execution / Uvicorn setup (Optional - for candidate to run locally) ---
if __name__ == "__main__":
    # Ensure data is cleaned before running the app for testing
    temp_conn = connect_db()
    if temp_conn:
        clean_database(temp_conn)
        temp_conn.close()

    app_instance = create_fastapi_app()
    uvicorn.run(app_instance, host="127.0.0.1", port=8000)
