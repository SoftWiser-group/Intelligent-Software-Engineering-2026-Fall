from multiprocessing import Queue, Process

def child(q):
    d = q.get()
    q.put(d["a"] == 4)

if __name__ == "__main__":
    q = Queue()
    q.put({"a": 4})
    p = Process(target=child, args=(q,))
    p.start()
    print("result:", q.get())
    p.join()
