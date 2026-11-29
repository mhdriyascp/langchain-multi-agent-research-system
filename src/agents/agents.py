import os

from dotenv import load_dotenv
from langchain.agents import create_agent
from langchain_core.output_parsers import StrOutputParser
from langchain_core.prompts import ChatPromptTemplate
from langchain_google_genai import ChatGoogleGenerativeAI

from src.tools.tools import scrap_url, web_search

load_dotenv()

# Initialize the Google Generative AI model
llm = ChatGoogleGenerativeAI(
    model="gemini-3.5-flash",
    temperature=0
)

# Search Agent: This agent is designed to perform web searches using the web_search tool. It can be used to find recent and reliable information on a given topic, returning titles, URLs, and snippets of the top search results.
def build_search_agent():
    # Define the tools to be used by the agent
    return create_agent(
        model=llm,
        tools=[web_search]
    )

# Reader Agent: This agent is designed to scrape and extract clean readable content from a given URL using the scrap_url tool. It employs multiple extraction strategies for better reliability, including trafilatura, readability, and a fallback full page extraction method. The function handles various exceptions such as timeouts and HTTP errors, returning appropriate messages in case of failure.
def build_reader_agent():
    # Define the tools to be used by the agent
    return create_agent(
        model=llm,
        tools=[scrap_url]
    )
    

# Writer Chain 

writer_prompt = ChatPromptTemplate.from_messages([
    ("system", "You are an expert research writer. Write clear, structured and insightful reports."),
    ("human", """Write a detailed research report on the topic below.

Topic: {topic}

Research Gathered:
{research}

Structure the report as:
- Introduction
- Key Findings (minimum 3 well-explained points)
- Conclusion
- Sources (list all URLs found in the research)

Be detailed, factual and professional."""),
])

writer_chain = writer_prompt | llm | StrOutputParser()


# Critic Chain

critic_prompt = ChatPromptTemplate.from_messages([
     ("system", "You are a sharp and constructive research critic. Be honest and specific."),
    ("human", """Review the research report below and evaluate it strictly.

Report:
{report}

Respond in this exact format:

Score: X/10

Strengths:
- ...
- ...

Areas to Improve:
- ...
- ...

One line verdict:
..."""),
])

critic_chain = critic_prompt | llm | StrOutputParser()