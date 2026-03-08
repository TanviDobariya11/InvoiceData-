from dotenv import load_dotenv
import os
import requests
import logging
import json
from langchain.tools import tool
from langchain.agents import create_agent
from langchain_groq import ChatGroq
from langchain.messages import HumanMessage
from fastapi import HTTPException

load_dotenv()

#get api_keys
api_key=os.getenv("Groq_api_key")
weather_api=os.getenv("weather_api")

Notes="notes.json"
Task="task.json"

# weather tool
@tool
def get_weathers(query:str):
    """fatched current weather and temperature"""
    try:

        url=f"https://api.openweathermap.org/data/2.5/weather?q={query}&appid={weather_api}&units=metric"
        response = requests.get(url)
        data = response.json()
        temperature = data["main"]["temp"]
        weather = data["weather"][0]["main"]
        logging.info("weather fatched!!")
        return f"Current temperature is {temperature} and {weather}"
    
    except:
        logging.error("weather not fatched!!")
        return "unable to fetch weather"

# Notes tool   
@tool
def save_note(query):
    """Save the all Notes"""    
    try:
        if os.path.exists(Notes):
            with open(Notes,'r') as file:
                notes=json.load(file)
        else:
            notes=[]
        notes.append(query)
        with open(Notes,'w') as file:
            json.dump(notes,file)
        logging.info("Notes added")
        return "Note saved"
    except:
        logging.error("Notes not saved!!")
        
       
 
@tool
def get_notes():
    """show the Notes"""
    try:
        with open(Notes,'r') as file:
            show_nots=json.load(file)
            if not show_nots:
                return "Notes Not Found"
        logging.info("Notes show")
        return "\n".join(show_nots)
    
    except:
        logging.error("Notes Not show")
        raise HTTPException(status_code=500,detail="notes not found")

# Tasks tool
@tool
def add_task(query):
    """Add task"""
    try:
        if os.path.exists(Task):
            with open(Task,'r') as file:
                tasks=json.load(file)
        else:
            tasks=[]
        new_task = {"task": query,"status": "Pending"}
        tasks.append(new_task)
        with open(Task,'w') as file:
            json.dump(tasks,file)
        logging.info("Notes added")
        return "Task added"
    except:
        logging.error("Task not saved!!")


@tool
def show_task():
    """show all task"""
    try:
        with open(Task,'r',encoding='utf-8') as file:
            show_task=json.load(file)
            if not show_task:
                return "Task Not Found"
        logging.info("Task show")
        result = ""

        for i, t in enumerate(show_task, start=1):
            result += f"{i}. {t['task']} ({t['status']})\n"
        print("DEBUG:", show_task)
        print("result:", result)
        return result
    
    except:
        logging.error("Task Not show")
        raise HTTPException(status_code=500,detail="Task not found")



@tool
def complete_task(index: int):
    """update the task complete"""
    try:
        with open(Task, "r") as f:
            tasks = json.load(f)

        tasks[index-1]["status"] = "Completed"

        with open(Task, "w") as f:
            json.dump(tasks, f)

        return "Task marked as completed."

    except:
        return "Invalid task index."

# llm model
model=ChatGroq(
    api_key=api_key,
    model="openai/gpt-oss-120b"
)

prompt=f"""
        - You are a helpful AI assistant.
        - you are follow the below rules.

        Rules:
        1. if user ask weather then you are call get_weathers tool and return current weather with temperature.
        2. if user ask add notes,you are call save_note tool and saved all the data into json file,respond "Note saved"
        3. if you are showing notes then call get_notes and  Return ONLY the all final answer with number format.
        4. if you are add task then called add_task tool,respond only "Task added".
        5.When the user asks to show tasks, call the show_task tool and return the tool output exactly as received with no extra text, format changes, or truncation.
        6. Do not give extra information.
        7. Do NOT explain your reasoning.
        8. Do NOT describe which tool you used.
        9.Do NOT include analysis or thinking.
        10.If the user asks to complete or update a task, identify the task number and call the complete_task tool with the index, then return "Task marked as completed."
        """



agent=create_agent(
    model=model,
    tools=[get_weathers,save_note,get_notes,add_task,show_task,complete_task],
    system_prompt=prompt
)

# call agent
def call_agent(query:str):
    response=agent.invoke({'messages': [HumanMessage(content=query)]})
    return response