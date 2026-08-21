"""
Slides Agent — general-purpose interactive presentation wizard.
Transforms any user-pasted text, notes, proposal, or topic into a custom PowerPoint (.pptx) deck.
Completely disconnected from company financial databases.
"""
import os
import json
from app.services.agent.state import AgentState
from app.services.agent.prompts import SLIDES_SYSTEM_PROMPT
from app.services.llm_client import call_llm


def slides_agent(state: AgentState) -> dict:
    chat_history = state.get("chat_history") or []
    file_refs = state.get("file_refs") or []
    prompt = state.get("prompt", "")
    
    # 1. Inspect previous wizard state from last assistant message
    last_assistant = next((m for m in reversed(chat_history) if m.get("role") == "assistant"), None)
    prev_meta = (last_assistant.get("metadata") or {}) if last_assistant else {}
    w_state = prev_meta.get("wizard_state") or {}
    current_stage = w_state.get("stage", "init")

    # -------------------------------------------------------------
    # STAGE 2: User answering preferences (slide count & images)
    # -------------------------------------------------------------
    if current_stage == "await_preferences":
        slide_count, want_images = _extract_preferences(prompt)
        
        # If user attached files right away with this message
        if file_refs:
            return _generate_deck(state, w_state, slide_count, file_refs)
            
        if want_images:
            ai_reply = (
                f"## 🖼️ Upload Images for Your {slide_count}-Slide Deck\n\n"
                f"Please upload your photos, diagrams, or charts using the **paperclip 📎 button** below.\n\n"
                f"I will automatically format and embed them into your presentation slides.\n\n"
                f"> *Tip: You can also reply \"continue without images\" to generate text-only slides.*"
            )
            return {
                **state,
                "ai_response": ai_reply,
                "metadata": {
                    "wizard_state": {
                        "stage": "await_images",
                        "slide_count": slide_count,
                        "images_wanted": True,
                        "topic": w_state.get("topic", prompt),
                        "pasted_data": w_state.get("pasted_data", ""),
                    }
                }
            }
        else:
            # User chose no images -> generate immediately
            return _generate_deck(state, w_state, slide_count, [])

    # -------------------------------------------------------------
    # STAGE 3: User uploaded image(s) or opted to skip
    # -------------------------------------------------------------
    elif current_stage == "await_images":
        slide_count = w_state.get("slide_count", 5)
        # Collect file references from current request or metadata
        all_images = list(file_refs)
        if not all_images and w_state.get("image_paths"):
            all_images.extend(w_state["image_paths"])
            
        return _generate_deck(state, w_state, slide_count, all_images)

    # -------------------------------------------------------------
    # STAGE 1 (INIT): New slides request / data pasted
    # -------------------------------------------------------------
    else:
        # If user provided files with the initial prompt (e.g. 📎 + "make slides from this")
        if file_refs:
            slide_count, _ = _extract_preferences(prompt)
            return _generate_deck(
                state,
                {"topic": prompt, "pasted_data": prompt},
                slide_count,
                file_refs
            )

        # Snippet preview of the user's topic or pasted text
        preview = prompt.strip()
        if len(preview) > 60:
            preview = preview[:57] + "..."

        ai_reply = (
            f"## 📊 Setting Up Your Presentation Deck\n\n"
            f"I've received your content for: **\"{preview}\"**.\n\n"
            f"Before generating your PowerPoint presentation, please let me know:\n\n"
            f"1. **How many slides** would you like? *(e.g. 5, 6, 8, 10 — default is 5)*\n"
            f"2. **Do you want to include custom images or charts?** *(Reply Yes or No)*\n\n"
            f"*Example reply: \"6 slides, yes\" or \"5 slides, no images\"*"
        )
        
        return {
            **state,
            "ai_response": ai_reply,
            "metadata": {
                "wizard_state": {
                    "stage": "await_preferences",
                    "topic": prompt,
                    "pasted_data": prompt,
                }
            }
        }


def _extract_preferences(text: str) -> tuple[int, bool]:
    """
    Deterministically parses slide count and image preference using LLM structured extraction.
    """
    extraction_prompt = (
        f"User response: \"{text}\"\n\n"
        f"Extract two parameters in JSON:\n"
        f"- slide_count: integer between 3 and 15 (default 5 if unspecified)\n"
        f"- want_images: boolean (true if user wants images/charts/photos, false if no/none/text-only)\n\n"
        f"Output ONLY valid JSON like: {{\"slide_count\": 6, \"want_images\": true}}"
    )
    try:
        resp = call_llm(
            system_prompt="You are a JSON parameter extractor. Return ONLY valid JSON.",
            user_prompt=extraction_prompt
        )
        data = json.loads(resp.get("text", "{}").strip().strip("```json").strip("```"))
        count = int(data.get("slide_count", 5))
        want_imgs = bool(data.get("want_images", False))
        return (max(3, min(15, count)), want_imgs)
    except Exception:
        # Fallback keyword parsing
        t = text.lower()
        want_imgs = any(w in t for w in ["yes", "image", "photo", "chart", "pic", "sure", "add"]) and "no" not in t
        import re
        num_m = re.search(r'\b([3-9]|1[0-5])\s*slides?\b|\b([3-9]|1[0-5])\b', t)
        count = int(num_m.group(1) or num_m.group(2)) if num_m else 5
        return (count, want_imgs)


def _generate_deck(state: AgentState, w_state: dict, slide_count: int, image_paths: list[str]) -> dict:
    """
    Synthesizes the user's provided data into a structured presentation deck.
    Purely based on user input. No database queries.
    """
    topic = w_state.get("topic", state.get("prompt", ""))
    pasted = w_state.get("pasted_data", topic)
    
    image_note = f"\nNote: {len(image_paths)} user image(s) will be embedded on the slides." if image_paths else ""
    
    user_prompt = (
        f"Presentation Request & Content Provided by User:\n"
        f"\"\"\"\n{pasted}\n\"\"\"\n\n"
        f"Target Slide Count: EXACTLY {slide_count} slides.{image_note}\n\n"
        f"Instructions:\n"
        f"1. Transform the provided text into a clean, comprehensive {slide_count}-slide presentation.\n"
        f"2. Organize the content logically (e.g. Overview, Key Sections/Themes, Detailed Points, Conclusion/Next Steps).\n"
        f"3. Format each slide strictly in markdown:\n"
        f"## Slide 1: [Slide Title]\n"
        f"- [Clear, punchy bullet point]\n"
        f"- [Clear, punchy bullet point]\n"
        f"- [Clear, punchy bullet point]\n\n"
        f"## Slide 2: [Slide Title]\n"
        f"...\n\n"
        f"Generate EXACTLY {slide_count} slides based ONLY on the user's provided material."
    )
    
    response = call_llm(
        system_prompt=SLIDES_SYSTEM_PROMPT,
        user_prompt=user_prompt
    )
    
    content = response.get("text", "")
    has_img_tag = f" *(with {len(image_paths)} embedded image{'s' if len(image_paths) > 1 else ''})*" if image_paths else ""
    
    formatted_response = (
        f"## 📊 Presentation Deck Ready ✅{has_img_tag}\n\n"
        f"{content}\n\n"
        f"---\n"
        f"📥 **Download PowerPoint:** [Download Presentation Deck (.pptx)](/api/v1/agent/messages/latest/pptx)"
    )
    
    return {
        **state,
        "ai_response": formatted_response,
        "metadata": {
            "is_slides": True,
            "slide_count": slide_count,
            "image_paths": image_paths,
            "wizard_state": {
                "stage": "completed",
                "slide_count": slide_count,
                "image_paths": image_paths,
            },
            "model_name": response.get("model_name"),
            "token_count": response.get("token_count"),
            "duration_ms": response.get("duration_ms"),
        }
    }
