
const form = document.getElementById("productForm");
const generateBtn = document.getElementById("generateBtn");
const resultsContainer = document.getElementById("resultsContainer");
const placeholder = document.getElementById("placeholder");
const message = document.getElementById("message");

function createElement(tag, className, content) {
    const element = document.createElement(tag);

    if (className) element.className = className;
    if (content !== undefined) element.textContent = content;

    return element;
}

function makeResultText(result) {
    const features = Array.isArray(result.features)
        ? result.features
        : [];

    return [
        result.seo_title || "",
        "",
        result.meta_description || "",
        "",
        "KEY FEATURES",
        ...features.map(feature => "- " + feature),
        "",
        result.description || ""
    ].join("\n");
}

function createInfoBox(title, content) {
    const box = createElement("div", "result-info");

    box.appendChild(createElement(
        "div",
        "result-info-title",
        title
    ));

    box.appendChild(createElement(
        "div",
        "result-info-text",
        content
    ));

    return box;
}

function renderResult(result, index) {
    const card = createElement("article", "result-card");

    card.appendChild(createElement(
        "h3",
        "",
        result.version || `Version ${index + 1}`
    ));

    card.appendChild(createInfoBox(
        "SEO TITLE",
        result.seo_title || ""
    ));

    card.appendChild(createInfoBox(
        "META DESCRIPTION",
        result.meta_description || ""
    ));

    const featureBox = createElement("div", "result-info");
    featureBox.appendChild(createElement(
        "div",
        "result-info-title",
        "KEY FEATURES"
    ));

    const featureList = createElement("ul", "result-feature-list");

    (Array.isArray(result.features) ? result.features : [])
        .forEach(feature => {
            featureList.appendChild(
                createElement("li", "", feature)
            );
        });

    featureBox.appendChild(featureList);
    card.appendChild(featureBox);

    const descriptionBox = createElement("div", "result-info");
    descriptionBox.appendChild(createElement(
        "div",
        "result-info-title",
        "PRODUCT DESCRIPTION"
    ));

    descriptionBox.appendChild(createElement(
        "div",
        "result-text",
        result.description || ""
    ));

    card.appendChild(descriptionBox);

    const actions = createElement("div", "result-actions");

    const copyButton = createElement(
        "button",
        "copy-btn",
        "Copy version"
    );

    copyButton.type = "button";

    copyButton.addEventListener("click", async () => {
        try {
            await navigator.clipboard.writeText(makeResultText(result));
            copyButton.textContent = "Copied!";

            setTimeout(() => {
                copyButton.textContent = "Copy version";
            }, 1500);
        } catch {
            if (message) {
                message.textContent =
                    "Copy failed. Please select and copy the text manually.";
            }
        }
    });

    const downloadButton = createElement(
        "button",
        "download-btn",
        "Download .txt"
    );

    downloadButton.type = "button";

    downloadButton.addEventListener("click", () => {
        const blob = new Blob([makeResultText(result)], {
            type: "text/plain;charset=utf-8"
        });

        const url = URL.createObjectURL(blob);
        const link = document.createElement("a");

        link.href = url;
        link.download = `nova-ai-version-${index + 1}.txt`;

        document.body.appendChild(link);
        link.click();
        link.remove();

        URL.revokeObjectURL(url);
    });

    actions.append(copyButton, downloadButton);
    card.appendChild(actions);

    return card;
}

form.addEventListener("submit", async event => {
    event.preventDefault();

    const formData = new FormData(form);

    const payload = {
        name: formData.get("name") || "",
        details: formData.get("details") || "",
        tone: formData.get("tone") || "Professional",
        platform: formData.get("platform") || "General",
        keywords: formData.get("keywords") || ""
    };

    if (!payload.name.trim() || !payload.details.trim()) {
        message.textContent = "Please enter your product name and features.";
        return;
    }

    generateBtn.disabled = true;
    generateBtn.textContent = "Generating...";

    message.textContent = "";
    resultsContainer.replaceChildren();
    placeholder.hidden = true;

    try {
        const response = await fetch("/generate", {
            method: "POST",
            headers: {
                "Content-Type": "application/json"
            },
            body: JSON.stringify(payload)
        });

        const data = await response.json();

        if (!response.ok) {
            throw new Error(data.error || "Generation failed.");
        }

        if (!Array.isArray(data.results) || data.results.length === 0) {
            throw new Error("No content was generated.");
        }

        data.results.forEach((result, index) => {
            resultsContainer.appendChild(renderResult(result, index));
        });

        message.textContent = "Your content is ready!";

    } catch (error) {
        placeholder.hidden = false;
        message.textContent = error.message || "Something went wrong.";
    } finally {
        generateBtn.disabled = false;
        generateBtn.innerHTML = "<span>✦ Generate Content</span><span>→</span>";
    }
});
