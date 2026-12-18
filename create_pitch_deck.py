from pptx import Presentation
from pptx.util import Inches, Pt
from pptx.dml.color import RGBColor

def create_pitch_deck(filename="TradeForce_PitchDeck.pptx"):
    prs = Presentation()
    
    # Define a generic slide layout
    title_slide_layout = prs.slide_layouts[0]
    content_slide_layout = prs.slide_layouts[1]
    
    # 1. Title Slide
    slide = prs.slides.add_slide(title_slide_layout)
    title = slide.shapes.title
    subtitle = slide.placeholders[1]
    title.text = "TradeForce Analytics Platform"
    subtitle.text = "Enterprise AI-Driven Business Intelligence\nGo-Live & Market Strategy"
    
    # 2. Problem Statement
    slide = prs.slides.add_slide(content_slide_layout)
    title = slide.shapes.title
    content = slide.placeholders[1]
    title.text = "The Problem"
    tf = content.text_frame
    tf.text = "Organizations struggle with data silos and delayed insights:"
    p = tf.add_paragraph()
    p.text = "• Manual data preparation consumes 80% of analyst time."
    p.level = 1
    p = tf.add_paragraph()
    p.text = "• Legacy BI tools require technical expertise, excluding business users."
    p.level = 1
    p = tf.add_paragraph()
    p.text = "• Lack of real-time proactive alerts leads to missed opportunities."
    p.level = 1
    
    # 3. The Solution (TradeForce)
    slide = prs.slides.add_slide(content_slide_layout)
    title = slide.shapes.title
    content = slide.placeholders[1]
    title.text = "The TradeForce Solution"
    tf = content.text_frame
    tf.text = "An autonomous, AI-powered analytics ecosystem:"
    p = tf.add_paragraph()
    p.text = "• Automated Data Integration (SQL, Web URLs, CSV, Excel)."
    p.level = 1
    p = tf.add_paragraph()
    p.text = "• Role-Based Interactive Dashboards for Managers & Employees."
    p.level = 1
    p = tf.add_paragraph()
    p.text = "• Advanced AI Consultant for NLP-to-SQL and predictive modeling."
    p.level = 1
    p = tf.add_paragraph()
    p.text = "• Enterprise-grade Semantic Layer for automated metric classification."
    p.level = 1
    
    # 4. Market Research & Competitors
    slide = prs.slides.add_slide(content_slide_layout)
    title = slide.shapes.title
    content = slide.placeholders[1]
    title.text = "Market Research & Competitors"
    tf = content.text_frame
    tf.text = "Positioning in a $30B+ BI Market:"
    p = tf.add_paragraph()
    p.text = "• PowerBI & Tableau: Traditional, steep learning curve, static."
    p.level = 1
    p = tf.add_paragraph()
    p.text = "• ThoughtSpot: Expensive, complex semantic modeling required."
    p.level = 1
    p = tf.add_paragraph()
    p.text = "• TradeForce (Us): Immediate ROI, AI-Native, Zero-Code data modeling, deeply integrated AI."
    p.level = 1
    
    # 5. Go-To-Market Strategy
    slide = prs.slides.add_slide(content_slide_layout)
    title = slide.shapes.title
    content = slide.placeholders[1]
    title.text = "Go-To-Market Strategy"
    tf = content.text_frame
    tf.text = "Phased Rollout Plan:"
    p = tf.add_paragraph()
    p.text = "• Phase 1: Direct sales to mid-market retail and pharma (Early Adopters)."
    p.level = 1
    p = tf.add_paragraph()
    p.text = "• Phase 2: Strategic partnerships with ERP integrators."
    p.level = 1
    p = tf.add_paragraph()
    p.text = "• Phase 3: SaaS self-serve model for global expansion."
    p.level = 1

    # 6. Financial Projections
    slide = prs.slides.add_slide(content_slide_layout)
    title = slide.shapes.title
    content = slide.placeholders[1]
    title.text = "Financial Projections"
    tf = content.text_frame
    tf.text = "Key Metrics (Year 1 - Year 3):"
    p = tf.add_paragraph()
    p.text = "• MRR Growth: Projected 15% MoM."
    p.level = 1
    p = tf.add_paragraph()
    p.text = "• CAC to LTV Ratio: Target 1:4."
    p.level = 1
    p = tf.add_paragraph()
    p.text = "• Break-even: Expected by Month 14 post-launch."
    p.level = 1

    # 7. Conclusion
    slide = prs.slides.add_slide(title_slide_layout)
    title = slide.shapes.title
    subtitle = slide.placeholders[1]
    title.text = "Thank You"
    subtitle.text = "Ready for Go-Live\nContact us for the demo"

    prs.save(filename)
    print(f"Successfully generated {filename}")

if __name__ == "__main__":
    create_pitch_deck()
