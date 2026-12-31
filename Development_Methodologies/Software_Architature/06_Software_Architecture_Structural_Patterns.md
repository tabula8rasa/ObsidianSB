---
title: "Lesson 6. Structural Design Patterns"
aliases:
  - "Structural Patterns"
  - "Structural Design Patterns"
tags:
  - software-architecture
  - design-patterns
---

# Lesson 6. Structural Design Patterns

Learn to choose a **structural design pattern** by identifying how objects need to fit together. For example, a file manager can use Composite to calculate the size of a file or a whole folder with the same call, `size()`.

## Lecture notes

A **design pattern** describes a reusable solution to a recurring design problem. Patterns save time and give developers a shared vocabulary. Each team still needs to adapt the solution to its system.

### Seven ways to organize objects

| Pattern | Problem | How it works |
| --- | --- | --- |
| **Composite** | Clients need to treat individual objects and groups uniformly. | Represent a part–whole hierarchy as a tree. Leaves and groups expose the same operations. |
| **Decorator** | An object needs extra behavior at runtime. | Wrap the object and keep its interface. This lets clients combine behaviors without creating a subclass for each combination. |
| **Adapter** | A class offers a different interface from the one a client expects. | Translate the client's calls. An object adapter uses composition, while a class adapter uses inheritance. |
| **Proxy** | Access to an object needs to be controlled. | Put a stand-in in front of the object. A remote proxy handles communication, a virtual proxy delays creation, and a protection proxy checks permissions. |
| **Facade** | A simple client task involves many parts of a complex subsystem. | Provide a small interface that coordinates the work behind the scenes. |
| **Flyweight** | Many small objects duplicate the same data. | Share common state across instances and keep the varying state separate. |
| **Bridge** | Two aspects of a design need to evolve independently. | Split the abstraction and its implementation into separate hierarchies. For example, sensor types can vary independently of the methods used to communicate with them. |

### Documenting the decision

The lecture treats the **design document** as the architect's main deliverable. It can reduce development costs by recording the system design, the risks, the reasons for each decision, and the alternatives the team rejected. Explain why each alternative fell short so later readers can tell whether the decision still holds.

Two standards offer different ways to organize that information.

- **IEEE 1016** describes design viewpoints that cover topics such as context, composition, and logical structure. These can guide the sections of a design document.
- **ISO/IEC/IEEE 42010** relates stakeholders to their concerns and to the viewpoints used to describe the architecture. A viewpoint defines how to construct a view that addresses particular concerns.

## Additional commentary

### When a pattern earns its place

A pattern gives you a design to adapt. You still write the code or choose a library that implements it. Patterns help most when the problem recurs, the solution has worked repeatedly, and the team understands the terminology.

Choosing a familiar pattern just because it has a name can add unnecessary abstractions and make code harder to read. Ask **which specific problem does this pattern solve in this system?**

### Composite in a file system

A file is a leaf. Its `size()` returns its byte count. A folder is a composite. Its `size()` asks each child for its size and adds the results. In this model, a folder containing a 20-byte file and a subfolder with a 30-byte file reports 50 bytes. The client never has to check which children are folders.

### Decorator in a stream

A basic input stream reads bytes. Wrap it in a buffering decorator to reduce calls to the underlying stream. Other decorators can handle compression and encryption. On the input side, they decompress and decrypt the data in the reverse order of the corresponding write operations. The caller still uses the same read interface.

### Facade for report generation

A document formatting subsystem might involve dozens of classes. A facade can coordinate those classes through a single method, `generateReport()`. The caller only needs to know how to request the report.

## Practice

The reporting subsystem now needs to restrict access to confidential reports. Authorized callers should keep using `generateReport()`. Choose a pattern, describe the call sequence, and record one risk and one rejected alternative in a short design note.

> [!question]- Check your answer
> A protection proxy can check permissions before forwarding a call to the facade. An unauthorized request should never reach the report generator. Direct access to the facade could bypass the check, so expose only the proxy to those callers. Putting checks in every client would make it easy for a new client to omit one.

---

[[05_Software_Architecture_Behavior_Modeling|Previous lesson]] · [[00_Software_Architecture_Index|Course index]] · [[07_Software_Architecture_Creational_Patterns|Next lesson]]
