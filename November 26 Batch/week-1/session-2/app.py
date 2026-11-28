import instructor
from google import genai
from google.genai.errors import ClientError
from pydantic import BaseModel, Field
import os
from dotenv import load_dotenv
import jsonref

load_dotenv()
api_key = os.getenv("GEMINI_API_KEY")

client = genai.Client(api_key=api_key)

corporate_text = """
MEMO RE: Q4 Scaling
Date: Oct 12, 2026
Written by: Jaymin
We need more cloud budget for the 'Extract Once, Judge Many' pipeline.
The architecture is bottlenecking. Tony and Marten will lead the review.
"""

print("=== STARTING PROMPT ENGINEERING PIPELINE ===\n")

try:
    # ---------------------------------------------------------
    # TECHNIQUE 1: ZERO-SHOT PROMPTING
    # ---------------------------------------------------------
    print("1. ZERO-SHOT OUTPUT:")
    zero_shot_prompt = f"Extract the author from this text: {corporate_text}"
    response_zero = client.models.generate_content(
        model='gemini-2.5-flash', contents=zero_shot_prompt
    )
    print(response_zero.text)
    print("-" * 40)

    # ---------------------------------------------------------
    # TECHNIQUE 2: FEW-SHOT PROMPTING
    # ---------------------------------------------------------
    print("2. FEW-SHOT OUTPUT:")
    few_shot_prompt = f"""
    Extract the author from the text. Respond ONLY with the name, and then a ?.
    Example 1 Input: "Memo: Server down. Written by Tony." -> Example 1 Output: Tony?
    Example 2 Input: "Update from Marten regarding sales." -> Example 2 Output: Marten?
    Real Input: {corporate_text}
    """
    response_few = client.models.generate_content(
        model='gemini-2.5-flash', contents=few_shot_prompt
    )
    print(response_few.text)
    print("-" * 40)

    # ---------------------------------------------------------
    # TECHNIQUE 3: CHAIN-OF-THOUGHT (CoT)
    # ---------------------------------------------------------
    print("3. CHAIN-OF-THOUGHT OUTPUT:")
    cot_prompt = f"""
    Analyze the following text to find the primary author.
    Think step-by-step. First, identify any names in the text. Second, look for
    keywords like 'Written by' or 'From' near those names. Third, declare the author.
    Text: {corporate_text}
    """
    response_cot = client.models.generate_content(
        model='gemini-2.5-flash', contents=cot_prompt
    )
    print(response_cot.text)
    print("-" * 40)


    # ---------------------------------------------------------
    # TECHNIQUE 4: MEGA-PROMPT + STRUCTURED JSON (ENTERPRISE GRADE)
    # ---------------------------------------------------------
    try:
        print("4. STRUCTURED JSON OUTPUT (PYDANTIC + INSTRUCTOR):")

        # A. Define the strict Pydantic Data Blueprint
        class DocumentMetadata(BaseModel):
            title: str = Field(description="The official title of the document.")
            author: str = Field(description="The name of the employee who wrote it. Use 'UNKNOWN' if missing.")
            summary: str = Field(description="A strict 1-sentence summary of the content.")

        # B. Patch the Gemini client with Instructor to unlock strict JSON mode
        instructor_client = instructor.from_genai(
            client=client,
            mode=instructor.Mode.JSON
        )

        # C. Craft the Mega-Prompt
        mega_prompt = f"""
        You are an expert corporate data extraction algorithm.
        CONTEXT: Processing raw text extracted from corporate PDFs.
        TASK: Extract the title, author, and a 1-sentence summary based on the provided schema.
        RULES: Do not guess. If data is missing, follow the schema instructions exactly.

        REAL INPUT:
        {corporate_text}
        """

        # D. Execute the API Call using response_model
        extracted_data = instructor_client.chat.completions.create(
            model='gemini-2.5-flash',
            messages=[{"role": "user", "content": mega_prompt}],
            response_model=DocumentMetadata # Forcing the AI to obey our Pydantic class
        )

        # E. The Result is now a Python Object, not a string!
        print(extracted_data.model_dump_json(indent=2))
        print("\n[System] Successfully extracted author directly into Python variable:", extracted_data.author)
        print("=== PIPELINE COMPLETE ===")
    except Exception as e:
        print("Some Error Occurred:", e)

except ClientError as e:
    print(e) 
except Exception as e:
    print(e)