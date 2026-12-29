# Languages of your course

As a course admin, you decide what your learners can choose in the Playground: which languages, which evaluators run them, which tools show a run, and whether the textbook is offered. You also arrange the languages in the menu. You do this in the **Languages** tab of the Admin Panel.

## A new course

A new course offers no language. Until you add one, it has no language menu, no Playground and no textbook. That is what you want for a course without programming. Otherwise, add your languages before your learners arrive.

A course that was created before this tab existed offers everything, including what is added to Source Academy later, until you save the tab for the first time. The tab then starts out listing everything, so remove what you do not want. After saving, your course offers only what is listed.

## Choosing languages

Press **Add language** and pick from the list; press **Remove** to take a language away. For each language you can set:

- **The name** your learners see, for example "Python Basics".
- **The textbook**: whether the textbook that goes with the language (SICP JS or SICPy) is offered.
- **The evaluators**: the ways of running a program. Tick those that your learners may use, rename them, and order them with the arrows. The first ticked one is the default. If you tick only one, learners see no evaluator menu.
- **The tools**, such as the Stepper or the CSE machine: add, rename, reorder and remove them.

A language that you add starts with one evaluator, no tools and its textbook offered, so remember to add the tools that you teach with.

## Menu groups

The language menu shows your **menu groups**, each with a submenu of its languages. Name them as you like: by language ("Python"), by week ("Weeks 1 to 4") or by topic ("Typed"). A language can be in several menu groups, and every language must be in at least one. A menu group that only holds a language of the same name shows as that language, without a submenu.

Menu groups also matter for your learners' work: the Playground keeps **one program per menu group**. Switching language within a menu group keeps the program in the editor; switching to another menu group brings up the program that was last written there. So put languages in the same menu group when learners should carry a program from one to the other, and in different ones when they should not.

## Saving

**Save** is available once you have changed something and the configuration is complete: a message above the button says what is missing. Learners see the change the next time they load Source Academy.

## The default language

Choose the language that learners start with in **Ground Control**, with the **Default language** selector. It lists the languages that your course offers. If you remove the default language from the course, learners start with the first one in the menu.

## What the choices do not do

The configuration decides what learners can **choose**. It does not stop a program from running:

- an assessment runs in the language that it was written for;
- a shared link opens in the language that it was made with;
- programs in the textbook run in the language of the chapter.

It also does not restrict the [modules](../developer/architecture/plugins-and-modules) that a program imports.

If Source Academy drops a language that your course lists, learners no longer see it, and the tab marks it as missing so that you can remove it.
