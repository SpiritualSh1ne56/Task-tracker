import os
import requests
from dotenv import load_dotenv
from configparser import ConfigParser


class LLM:
    BASE_URL = "https://openrouter.ai/api/v1"
    
    def __init__(self, api_key: str = None, model: str = None, temperature: float = None):
        load_dotenv()
        
        config = ConfigParser()
        config_path = os.path.join(os.path.dirname(__file__), 'config.ini')
        config.read(config_path)
        
        self.api_key = api_key or os.environ.get("OPENROUTER_API_KEY")
        if not self.api_key:
            raise ValueError("API key is required. Set OPENROUTER_API_KEY environment variable.")
        
        self.model = model or config.get('LLM', 'model', fallback='openai/gpt-4o-mini')
        self.temperature = temperature if temperature is not None else config.getfloat('LLM', 'temperature', fallback=0.7)
        
        system_prompt_path = os.path.join(os.path.dirname(__file__), 'system_prompt.txt')
        if os.path.exists(system_prompt_path):
            with open(system_prompt_path, 'r') as f:
                self.default_system_prompt = f.read().strip()
        else:
            self.default_system_prompt = None
    
    def invoke(self, prompt: str, system_prompt: str = None, **kwargs) -> str:
        headers = {
            "Authorization": f"Bearer {self.api_key}",
            "Content-Type": "application/json",
        }
        
        messages = []
        effective_system_prompt = system_prompt if system_prompt is not None else self.default_system_prompt
        if effective_system_prompt:
            messages.append({"role": "system", "content": effective_system_prompt})
        messages.append({"role": "user", "content": prompt})
        
        data = {
            "model": self.model,
            "messages": messages,
            "temperature": self.temperature,
            **kwargs,
        }
        
        response = requests.post(
            f"{self.BASE_URL}/chat/completions",
            headers=headers,
            json=data,
            timeout=60,
        )
        response.raise_for_status()
        
        result = response.json()
        return result["choices"][0]["message"]["content"]


def main():
    llm = LLM()
    request = "Hello, help me with my task: Run Django server."
    print("Sending request: " + request)
    answer = llm.invoke(request)
    print(answer)


if __name__ == '__main__':
    main()
