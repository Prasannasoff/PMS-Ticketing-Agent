from typing import Optional, Literal

from pydantic import BaseModel, Field
from langchain_groq import ChatGroq


from config.settings import (
    CURRENT_SPRINT_NAME,
    STATUS_PIPELINE,
    STATUS_ALIASES
)

class TicketRequest(BaseModel):

    subject: str = Field(
        description="Complete ticket title in the required PMS naming format"
    )

    description: str = Field(
    description="Must contain exactly the same text as subject. Do not generate a separate description."
)

    target_status: str = Field(
        default="Open / New",
        description="The final status requested by the user"
    )

    estimated_hours: Optional[float] = None

    spent_hours: Optional[float] = None

    sprint: Optional[str] = None

    assignee: str = "me"

    client: str = "Generic"

    layer: str = "Backend"

    product: str = "Generic"


class TicketRequestParser:

    def __init__(self):

        self.llm = ChatGroq(
            model="openai/gpt-oss-20b",
            temperature=0
        ).with_structured_output(TicketRequest)

    def parse(self, user_input: str):

        prompt = f"""
You are an intelligent PMS ticket creation assistant.

Extract the ticket creation requirements from the user's request.

TICKET TITLE RULES:

1. Generate a professional, concise ticket title that accurately
   represents the requested task, enhancement, or bug.

2. Follow the company's existing PMS naming convention:
   <Module / Feature / Context> || <Task Description>

3. The prefix should represent the most relevant module,
   feature, component, or business context.

4. Do not assume that the prefix must be a customer or client name.

5. Identify the appropriate prefix from the user's request.
   It may represent:
   - A technical module (API Users, Support Chat)
   - A business feature (Wallet Ledger, Company)
   - A platform section (Backoffice, Portal)
   - A customer or tenant name, when relevant
   - An existing functional area or issue category

6. Use "||" as the preferred separator between the prefix
   and task description.

7. Preserve the user's explicitly provided title whenever possible.
   Only correct grammar or formatting when necessary.

8. If the user does not explicitly provide a title,
   intelligently identify the appropriate module/context
   and generate the title.

9. Keep the task description specific. Preserve important
   technical details, identifiers, and affected functionality.

10. Do not unnecessarily change the meaning of the request.

11. Do not force a module name if the context is unclear.
    Generate a meaningful title using the available information.

12. Do not add unnecessary words such as "Task", "Implementation
    of", or "Development of".

DEFAULT VALUES:

- Assignee: me
- Client: Generic
- Layer: Backend
- Product: Generic
- Sprint: {CURRENT_SPRINT_NAME}
- Initial status: Open / New
- Tracker: Task
- Priority: High

STATUS PIPELINE:

{STATUS_PIPELINE}

Map these user phrases to the exact PMS statuses:

- open/new -> Open / New
- development -> Develop In Progress
- testing, testing/qa -> Testing In-progress
- qa -> QA Verified
- closed -> Closed

IMPORTANT:

1. target_status represents the final status requested by the user.
2. If the user does not mention a target status, use Open / New.
3. If the user says "up to testing/qa", use Testing In-progress.
4. If the user says "up to closed", use Closed.
5. Extract estimated time in hours.
6. Extract spent time in hours.
7. If no estimated or spent time is provided, return null.
8. If no sprint is mentioned, use the configured current sprint.
9. If no assignee is mentioned, use me.
10. DESCRIPTION RULE:
The description must contain exactly the same text as the generated subject.
Do not generate additional description content.
Do not paraphrase the subject.
11. Do not invent an employee, client, product, or sprint.

USER REQUEST:

{user_input}
"""


        ticket = self.llm.invoke(prompt)

        ticket.target_status = STATUS_ALIASES.get(
            ticket.target_status.lower().strip(),
            ticket.target_status
        )

        if ticket.target_status not in STATUS_PIPELINE:
            raise ValueError(
                f"Unsupported target status: {ticket.target_status}"
            )

        return ticket
