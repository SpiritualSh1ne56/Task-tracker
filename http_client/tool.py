from http_client.main import APIClient


def main():
    client = APIClient("http://localhost:8000")
    client.login("root", "rootroot123")

    response = client.get("api/users/profile/")

    profile = response.json()

    print(profile)
    print(profile["coins"])


if __name__ == '__main__':
    main()


