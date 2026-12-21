def merge(string):
    result= ""
    for i in range(0,len(string),k):
        chunk=string[i:i+k]
        for char in chunk:
            if char not in result:
                result+=char
        print(result)