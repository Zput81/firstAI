from google import genai
from google.genai import types
import os
from dotenv import load_dotenv
import sys
from functions.get_files_info import schema_get_files_info, schema_get_file_content, schema_run_python_file, schema_write_file, call_function

def main():
    print("Hello from firstai!")

    load_dotenv()
    api_key = os.environ.get("GEMINI_API_KEY")
    client = genai.Client(api_key=api_key)
    verbose = len(sys.argv) == 3 and sys.argv[2] == "--verbose"
    
    system_prompt = """
    You are a helpful AI coding agent.

    When a user asks a question or makes a request, make a function call plan. You can perform the following operations:

    - List files and directories
    - Read file contents
    - Execute Python files with optional arguments
    - Write or overwrite files

    All paths you provide should be relative to the working directory. You do not need to specify the working directory in your function calls as it is automatically injected for security reasons.
    """

    user_prompt = sys.argv[1]
    
    available_functions = types.Tool(
    function_declarations=[
        schema_get_files_info,
        schema_get_file_content,
        schema_run_python_file,
        schema_write_file
    ]
)
    talking = [
        types.Content(role="user", parts=[types.Part(text=user_prompt)])
    ]
    max_turns = 20
    for turn in range(max_turns):
        response = client.models.generate_content(
        model="gemini-2.0-flash-001",
        contents=talking,
        config=types.GenerateContentConfig(tools=[available_functions],system_instruction=system_prompt),
)
        talking.append(response.candidates[0].content)
        
        if response.function_calls:
            for func_call in response.function_calls:
                call_result = call_function(func_call, verbose)
                talking.append(call_result)
        
        else:
            print("Final response")
            print(response.text)
            break

if __name__ == "__main__":
    main()
