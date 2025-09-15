from fastapi import FastAPI, HTTPException
from fastapi.middleware.cors import CORSMiddleware
from pydantic import BaseModel
import sys
import io
import contextlib
import traceback
from typing import Dict, Any

app = FastAPI(
    title="Python Code Executor API",
    description="Execute Python code safely and return results or errors",
    version="1.0.0"
)

app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

class CodeRequest(BaseModel):
    code: str

class CodeResponse(BaseModel):
    success: bool
    output: str = ""
    error: str = ""
    execution_time: float = 0.0

@app.get("/")
async def root():
    return {"message": "Python Code Executor API", "version": "1.0.0"}

@app.get("/health")
async def health():
    return {"status": "healthy"}

@app.post("/execute", response_model=CodeResponse)
async def execute_code(request: CodeRequest):
    """
    Execute Python code and return the result.
    
    - **code**: Python code to execute
    """
    import time
    start_time = time.time()
    
    # Capture stdout and stderr
    stdout_capture = io.StringIO()
    stderr_capture = io.StringIO()
    
    try:
        # Create a restricted execution environment
        exec_globals = {
            '__builtins__': {
                'print': print,
                'len': len,
                'str': str,
                'int': int,
                'float': float,
                'bool': bool,
                'list': list,
                'dict': dict,
                'tuple': tuple,
                'set': set,
                'range': range,
                'enumerate': enumerate,
                'zip': zip,
                'map': map,
                'filter': filter,
                'sum': sum,
                'min': min,
                'max': max,
                'abs': abs,
                'round': round,
                'sorted': sorted,
                'reversed': reversed,
                'any': any,
                'all': all,
            }
        }
        exec_locals = {}
        
        # Redirect stdout and stderr
        with contextlib.redirect_stdout(stdout_capture), \
             contextlib.redirect_stderr(stderr_capture):
            
            # Execute the code
            exec(request.code, exec_globals, exec_locals)
        
        execution_time = time.time() - start_time
        output = stdout_capture.getvalue()
        
        return CodeResponse(
            success=True,
            output=output,
            execution_time=execution_time
        )
        
    except Exception as e:
        execution_time = time.time() - start_time
        error_output = stderr_capture.getvalue()
        
        # Create beginner-friendly error messages
        error_type = type(e).__name__
        error_message = str(e)
        
        # Extract line number from traceback
        line_number = None
        try:
            tb_lines = traceback.format_exc().split('\n')
            for line in tb_lines:
                if 'File "<string>"' in line and 'line' in line:
                    line_number = line.split('line ')[1].split(',')[0]
                    break
        except:
            pass
        
        # Create simplified error message with suggested fixes
        if error_type == "NameError":
            var_name = error_message.split("'")[1] if "'" in error_message else "variable"
            simple_error = f"❌ Variable '{var_name}' is not defined.\n💡 Fix: Create the variable first, like: {var_name} = 'some_value'"
        elif error_type == "SyntaxError":
            simple_error = f"❌ Syntax Error: There's a problem with your Python code syntax\n💡 Fix: Check for missing parentheses (), quotes '', or colons :"
        elif error_type == "IndentationError":
            simple_error = f"❌ Indentation Error: Check your code indentation\n💡 Fix: Use consistent spaces (4 spaces recommended) for each indentation level"
        elif error_type == "TypeError":
            if "unsupported operand" in error_message:
                simple_error = f"❌ Type Error: Can't perform this operation between these data types\n💡 Fix: Make sure you're using compatible types (e.g., numbers with numbers)"
            elif "not callable" in error_message:
                simple_error = f"❌ Type Error: Trying to call something that isn't a function\n💡 Fix: Check if you meant to use square brackets [] instead of parentheses ()"
            else:
                simple_error = f"❌ Type Error: {error_message}\n💡 Fix: Check that you're using the right data types"
        elif error_type == "ValueError":
            if "invalid literal" in error_message:
                simple_error = f"❌ Value Error: Can't convert text to number\n💡 Fix: Make sure the text contains only numbers, like int('123') not int('abc')"
            else:
                simple_error = f"❌ Value Error: {error_message}\n💡 Fix: Check that your values are in the expected format"
        elif error_type == "ZeroDivisionError":
            simple_error = f"❌ Cannot divide by zero\n💡 Fix: Make sure your divisor is not zero. Use an if statement to check first"
        elif error_type == "IndexError":
            simple_error = f"❌ Index Error: Trying to access an item that doesn't exist in the list\n💡 Fix: Check list length with len(my_list) or use valid indices (0 to len-1)"
        elif error_type == "KeyError":
            key_name = error_message.strip("'\"") if error_message else "key"
            simple_error = f"❌ Key Error: The dictionary key '{key_name}' doesn't exist\n💡 Fix: Check available keys with my_dict.keys() or use my_dict.get('{key_name}', default_value)"
        elif error_type == "AttributeError":
            simple_error = f"❌ Attribute Error: This object doesn't have that method or property\n💡 Fix: Check available methods with dir(my_object) or verify the correct spelling"
        else:
            simple_error = f"❌ {error_type}: {error_message}\n💡 Fix: Check your code for common mistakes like typos or missing imports"
        
        # Add line number if available
        if line_number:
            simple_error += f" (Line {line_number})"
        
        return CodeResponse(
            success=False,
            output=stdout_capture.getvalue(),
            error=simple_error,
            execution_time=execution_time
        )

if __name__ == "__main__":
    import uvicorn
    uvicorn.run(app, host="0.0.0.0", port=8000)
