import os
import subprocess
from google.genai import types

def get_files_info(working_directory, directory="."):
    
    full = os.path.join(working_directory, directory)
    working = os.path.abspath(working_directory)
    absolute = os.path.abspath(full)

    if not absolute.startswith(working):
        return f'Error: Cannot list "{directory}" as it is outside the permitted working directory'
    
    if not os.path.isdir(full):
        return f'Error: "{directory}" is not a directory'
    
    list = []
    for i in os.listdir(full):

        filled = os.path.join(full, i)

        try:
            is_dir = os.path.isdir(filled)

            size = os.path.getsize(filled)
        
            formatted_line = f'- {i}: file_size={size}, is_dir={is_dir}'
        
            list.append(formatted_line)
        
        except Exception as e:
            return f"Error: {e}"
    
    return "\n".join(list)

def get_file_content(working_directory, file_path):

    full = os.path.join(working_directory, file_path)
    working = os.path.abspath(working_directory)
    absolute = os.path.abspath(full)

    if not absolute.startswith(working):
        return f'Error: Cannot read "{file_path}" as it is outside the permitted working directory'
    
    if not os.path.isfile(full):
        return f'Error: File not found or is not a regular file: "{file_path}"'
    
    max_chars = 10000
    
    try:
        with open(full, "r") as f:
            file_content_string = f.read(max_chars)
    except Exception as e:
        return f"Error: {e}"
    
    if len(file_content_string) == max_chars:
        file_content_string += f'[...File "{file_path}" truncated at 10000 characters]'

    return file_content_string

def write_file(working_directory, file_path, content):

    working = os.path.abspath(working_directory)

    if os.path.isabs(file_path):
        absolute = os.path.abspath(file_path)
    else:
        absolute = os.path.abspath(os.path.join(working_directory, file_path))

    common = os.path.commonpath([working, absolute])
    if common != working:
        return f'Error: Cannot write to "{file_path}" as it is outside the permitted working directory'
    
    try:
        dir_name = os.path.dirname(absolute)
        if not os.path.exists(dir_name):
            os.makedirs(dir_name)

        with open(absolute, "w") as f:
            f.write(content)
    
    except Exception as e:
        return f"Error: {e}"
    
    return f'Successfully wrote to "{file_path}" ({len(content)} characters written)'

def run_python_file(working_directory, file_path, args=[]):

    working = os.path.abspath(working_directory)

    if os.path.isabs(file_path):
        absolute = os.path.abspath(file_path)
    else:
        absolute = os.path.abspath(os.path.join(working_directory, file_path))

    common = os.path.commonpath([working, absolute])
    if common != working:
        return f'Error: Cannot execute "{file_path}" as it is outside the permitted working directory'
    
    if not os.path.isfile(absolute):
        return f'Error: File "{file_path}" not found'
    
    if not absolute.endswith(".py"):
        return f'Error: "{file_path}" is not a Python file.'
    
    try:
        completed_process = subprocess.run(
            ["python", absolute, *args],
            capture_output=True,
            text=True,
            cwd=working,
            timeout=30
        )
    except Exception as e:
        return f"Error: executing Python file: {e}"
    
    stdout = completed_process.stdout
    stderr = completed_process.stderr
    return_code = completed_process.returncode

    if not stdout and not stderr:
        return "no output produced."
    
    result = ""
    if stdout:
        result += f"STDOUT:\n{stdout}"
    if stderr:
        if result:
            result += "\n"
        result += f"STDERR:\n{stderr}"
    if return_code != 0:
        if result:
            result += "\n"
        result += f"Process exited with code {return_code}"
    return result

schema_get_files_info = types.FunctionDeclaration(
    name="get_files_info",
    description="Lists files in the specified directory along with their sizes, constrained to the working directory.",
    parameters=types.Schema(
        type=types.Type.OBJECT,
        properties={
            "directory": types.Schema(
                type=types.Type.STRING,
                description="The directory to list files from, relative to the working directory. If not provided, lists files in the working directory itself.",
            ),
        },
    ),
)

schema_get_file_content = types.FunctionDeclaration(
    name="get_file_content",
    description="Reads the contents in a specified file and returns the file's contents as a string. Requires the file path",
    parameters=types.Schema(
        type=types.Type.OBJECT,
        properties={
            "file_path": types.Schema(
                type=types.Type.STRING,
                description="The path to the file to read"
            ),
        },
    ),
)

schema_run_python_file = types.FunctionDeclaration(
    name="run_python_file",
    description="Executes a python file at the given path. Returns the execution output or an error message if execution fails",
    parameters=types.Schema(
        type=types.Type.OBJECT,
        properties={
            "file_path": types.Schema(
                type=types.Type.STRING,
                description="the path to the file to execute"
            ),
            "args": types.Schema(
                type=types.Type.ARRAY,
                description="Optional command line arguments to pass to the Python script",
                items=types.Schema(type=types.Type.STRING)
            ),
        },
    ),
)

schema_write_file = types.FunctionDeclaration(
    name="write_file",
    description="Writes the specified content to the file at the given path. Creates the file and any missing directories if they do not exist",
    parameters= types.Schema(
        type=types.Type.OBJECT,
        properties={
            "file_path": types.Schema(
                type=types.Type.STRING,
                description="the path to the file to write if file does not exist will make new file"
            ),
            "content": types.Schema(
                type=types.Type.STRING,
                description="the content to write to the file"
            ),
        },
    ),
)

def call_function(function_call_part, verbose=False):
    if verbose == True:
        print(f"Calling function: {function_call_part.name}({function_call_part.args})")
    else:
        print(f" - Calling function: {function_call_part.name}")

    function_map = {
        "get_files_info": get_files_info,
        "get_file_content": get_file_content,
        "run_python_file": run_python_file,
        "write_file": write_file
    }

    if function_call_part.name in function_map:
        actual_function = function_map[function_call_part.name]
        function_call_part.args["working_directory"] = "./calculator"
        result = actual_function(**function_call_part.args)
        return types.Content(
    role="model",
    parts=[
        types.Part.from_function_response(
            name=function_call_part.name,
            response={"result": result},
            )
        ],
    )
    else:
        return types.Content(
            role="model",
            parts=[
                types.Part.from_function_response(
                name=function_call_part.name,
                response={"error": f"Unknown function: {function_call_part.name}"},
                )
            ],
        )