{% load wagtailadmin_tags static %}
function createElementFromHTML(htmlString) {
    var div = document.createElement('div');
    div.innerHTML = htmlString.trim();

    // Change this to div.childNodes to support multiple top-level nodes.
    return div.firstChild;
}
function insertAfter(newNode, existingNode) {
    existingNode.parentNode.insertBefore(newNode, existingNode.nextSibling);
}

function insertAsFirstChild(newNode, parentNode) {
    parentNode.insertBefore(newNode, parentNode.firstChild);
}

function addSideMenuElement(id, content, href) {
    console.log("addSideMenuElement");
    console.log($(".sidebar__inner"));
    console.log($(".sidebar__inner").length);
    let sidebarinner = $(".sidebar__inner")[0];

    let newSideMenulement = createElementFromHTML(`<a id="${id}" class="sidebar-menu-item__link ">${content}</a>`)
    newSideMenulement.href = href;
    let nicePaddingElement = document.createElement('div');
    nicePaddingElement.classList.add('language-converter')
    nicePaddingElement.classList.add('nice-padding')
    nicePaddingElement.appendChild(newSideMenulement);
    insertAsFirstChild(nicePaddingElement, sidebarinner);
    console.log(nicePaddingElement);
    console.log(sidebarinner);
}
addEventListener("DOMContentLoaded", (event) => {
    changeLangElementID = 'change-lang';
    changeLangElementHref = '{% url "switch_lang" %}';
    changeLangElementContent = '<img src="{% static "wagtail_django_admin/language-switcher.png" %}" style="height: 50px; width: 50px;">';
    console.log(changeLangElementContent);
    addSideMenuElement(changeLangElementID, changeLangElementContent, changeLangElementHref)
});