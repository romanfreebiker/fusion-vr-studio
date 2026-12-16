# LDHconnect V32 - Roman
import adsk.core
import adsk.fusion
import traceback
import os
import base64
import webbrowser
from pathlib import Path
from html import escape
from collections import Counter
from urllib.parse import quote

VERSION = 'V32-J102'  # Candidato local, no producción
from . import planos as ldh_planos
_planos_session = None
_planos_event = None
_PLANOS_EVENT_ID = 'Roman_LDHconnectV2_IniciarPlanos'
import time
CONFIGURATION_URL = 'https://tallermantenimiento.github.io/GESTION-TALLER-V2/modulos/configuracion.html'
TAB = 'Roman_LDHconnectV2_Tab'
PANEL = 'Roman_LDHconnectV2_Panel'
WORKSPACE = 'FusionSolidEnvironment'
COMMANDS = (
    ('Nestra', 'NESTRA', 'Abrir seleccion de chapas NESTRA'),
    ('Despiece', 'Despiece mm', 'Enviar despieces a Configuracion LDH'),
    ('Eskala', 'ESKALA', 'Enviar disenos 3D'),
    ('Stickers', 'PEGATINAS', 'Colocar calcomanias de montaje en caras planas'),
    ('Planos', 'Planos', 'Crear y vincular dibujos al diseño'),
    ('Config', 'Configuracion', 'Estado de LDHconnect'),
    ('Knife', 'SIERRA', 'Despiece manual directo: solo en archivo de prueba'),
    ('SawOrganize', 'Organizar auxiliares SIERRA', 'Agrupar superficies auxiliares ocultas sin realizar cortes'),
    ('SawModels', 'Organizar modelos SIERRA', 'Agrupar despieces por modelo original sin realizar cortes'),
)
_handlers = []
_ui = None


ICON_DATA = {'Nestra': {'16x16.png': 'iVBORw0KGgoAAAANSUhEUgAAABAAAAAQCAYAAAAf8/9hAAACCElEQVR4nKWSvWpVURCFv7X3PufmmgSMiNpplygErQRbxcJGCwvfIEEUKwuxSh5CLXwCLXwGC3sRUgT8I0RFEUIwNyc352cvi3tvIKBBcKrNHuabNWsG/jMEsHj30VxbzF3p9ocFzoI4Tneg4DJkHRTkbKZmPKyrtffPVj8JYH5p5ZV6U4uuhxu2IhiEBaEjlFWXhgELIIvcj3G28PBkW/pSAjCccL33HHQZKCRyDFHbbfrxduHF01OxWR00GOGZvsL69szLq59vLp9PP2fTeI4Kwjml4rZCBExMCQ3q7Xc7c6+vnd69lQXZQCkGFFu1414fmCgIiNpNvQcqkE2bBNoKScNfVdPtthiUSxFxrxIEJoBROCqE/kRBiAnadlrZkjT6hNFbPjB1AgiCys4f3bkAW1g4fC3I+ag1TgBTJrzH3UMpJDnnHg4KGpxJTUZCsu2/AyrIFxXi/dEIgSYmXHffN9vevVMeYqPxGH8EAOrIed/ZBaNuAg0BbDwuto2RfAggyeCCEHoTE5USNN2x/S6VZRFVg7IJZSE6h94hgE0w+ZvMGnYaNUIZfbkxt/ERx/UCjJQTxLOp+RDgwviGYH5p5Y3Kqcb1/qZFZCQZQy7V7R1PzfRkFyHYFf04aLkeU7EwvkQ/QLpjIUyY2BUFNSl+bYqdA6dacuqVMbpaXn/yeOuoFf9T/AYZ4/ifTZhmngAAAABJRU5ErkJggg==', '32x32.png': 'iVBORw0KGgoAAAANSUhEUgAAACAAAAAgCAYAAABzenr0AAADwklEQVR4nO1XzWtcVRw953fffUknTqFaDX6hKBItutC6chWluFDcCBG3FiwuRdoiXZgO1KC4c6FtFAQ/FrYLV4FioeAfkJW0CG6sdeGinTFJ5/O+e4+LiUkm8yZt05RsPJvhvTnvd8679/7OvQ/YZXDgambGHdx3yIDFuyq6OD9fANDg3dlZu6uqI8A18VotPfXu7CFfueelotvqUXI7q0QBBpKafCB89kutVgAiMXPW4dxbaeq92qu0bCGrVJ1lHrBbGRBBKcGRfbq2YgJFTFAsEFYaC65+4M3LBy4V2cF9DVsEIqTprFJ1YaV+XuIFxNg2l8VRBSMiINIM+68XY61r3UoTHkAq5xsTn/TLDzrDccBe7+WXxlGrLWfrI8Ql87ko+0mpeyHfu/+N0FyWUDIVpBwzGotw+cvax/oqfwbZE69gqRfBTXxBcEakop2/f+Xk40dqHxjUdGMtAcCaAUkOJKVE0b/tJqpzKUVwxFTQGdhr4+ARffPXtRcOP/Jo9Wgr68K7QX4SkDuifqOLE8enL37foGyDyWyoME1E+ic0l0LRaQVAvkReNNKl2F6cz8LYp881ukvdsNzsBQF+MzczUoqNyni3t7nSkIFVGEEPCBwqCAASQQIqVq+NhFf/DfwgEwJBqFxrV3r/fwMbMWoNAJAAqv+7GezfI7eInjswIMBojoQ8zVhCIc2AoihZoHdoQEqEoaeY2hCDYhoWIQVFEujsqAGlCFD3/36mdgrAmZs9/F+aFHSudKZu1wBIkGxOHZl90U3sfS20msHKdkVSIJmjl349fWrOlLa9FgYMkAbIVhI1Pb6nWlPcIorNoJ4BsDmDEli2VG7TwCqMUjO0V0Lsdm4axdtSvYmBvonbiuLtY9eDaNcN7FgS9nc9Sho6mEkCwPID24gklKNlJJSP6ILVJAw5UDDpeeczEkLu3WA3SKDPiG5AHkIcapVhA6RMXEkpNiQEpVRmUgTogA5g2uOeXVaMdYdUKA3VVIq03FS/1xdhpAERphiTkB52UZ+r27xIn4YeWEdCNGLq8CfVE9f//PbpG9d/bLUAVDbRWkDwkRXk6bu/H8oynxxga0fX9UOpkFQEg/RhkfEoiphIG57RgdEC4DvZz/XJdB6T/aJLo8ii8zDn/UTqhbYbf0xAv5eJ2ZOculqZkG//YH7s5dTrgetRvzUI9WPhVsgWmWUdxOKd305/tICZs2tbLbH6WTF17Ouqa15V7LS2l61b4b79cH9c0eVzX9wo+3vnBUdhw3doiai4YUDuAoiNxf8F8vzCF1KYeXYAAAAASUVORK5CYII=', '64x64.png': 'iVBORw0KGgoAAAANSUhEUgAAAEAAAABACAYAAACqaXHeAAAA+UlEQVR4nO2asQ3CMBQFDWIKFqBnKTagRbRswFL0LMAaUCFR2OBINpf437VxovdPLym+kpKIiEhYVt8u7g7n57+C9OZ+PWVnXZduGGn4lMrzZAWMNvyb3FzFBkRhU3Oo9P4sgV9ttgFTDvf4Nny263HZN3v+9niram34BiiADkCjADoAjQLoADQKoAPQKIAOQKMAOgCNAugANAqgA9CEFzBpJbbk5WiJ8A0IL2BWW2GC8A1QAB2ARgF0ABoF0AFoFEAHoFEAHYBGAXQAGgXQAWjCC5jVTrD217aW2ICaQ6P+PJ2SDcgLoBeVvcjNVWzAaBJGm0dERFrwApPzK8PGG05KAAAAAElFTkSuQmCC'}, 'Despiece': {'16x16.png': 'iVBORw0KGgoAAAANSUhEUgAAABAAAAAQCAYAAAAf8/9hAAAB1klEQVR4nI2Tv2tTURTHz/3x8hpKAi8OirhYxLRa6pAGB30tFHHpIkLAXUwaqqWbzXTzgtgiii0uvqforosZA3FwrOAoJn+AlA42DxX6mty8r4N5Gtq0yWe7cL7f7znn3ks0AgBY35EdWzgQpTgRES3cPT19f2Ot58iIMNxIAZyIyPf91LWHz7cnHjzF5eVHL/8bn2QSJS8WLbu09fn99lcslDb3LyxvYKpY8aKagQ4K4A5jIeBbc2tva83dVnbm7CmdszPy2Yd6R8YTht7//ebK3lT+qIFSnBwnpMWiZc9M1lZu3ci61br+9n1XJuImOOdhyKSAPlhtnsELfmRmxwkB37KnL9aaOz+ybrWuc3ZGJuMmQlAIbgjqBIWmW94i6r+SEZIhDIF2kG+45VfzSslPjqP5X+1oyYfFvQ7AiBiuF9ctJMdqq7dvjpQcNc5IKT6xQ+dihvEu0Lh6PpXQd+Zm5Wb1I7qgUBimQGew+N8OJgvlkkymHnd/tg4C3TVjkkMIcWJyBKdcTjT2Lj3Rv1oui4+bMUO2ibFjZz4M6+2BiBjSSxVPjI3fg24T2kGh4TleJu8aX7xCZ5C4D7Do6aaXKq/TebVCRDSvlBwiHNRNj+gvDOEPpjoTonWndWAAAAAASUVORK5CYII=', '32x32.png': 'iVBORw0KGgoAAAANSUhEUgAAACAAAAAgCAYAAABzenr0AAADuElEQVR4nL2XQWgcVRzGv/9787Kzm81CYpT0VIy2C6FtDpES9RCCCGFW01jYQldRJPKCoVV6VpgMxV492MuOSAUhULcl7Wqq9lCoh1bBWGJLYNOrFkKbmoSYbHZm3vOQbMwmu5umu+t3GYaZed/vve8//3kDNErJJAc0NWz8qrJttuXs/4Xos20DAOLS6X/x7dOxMkAlqnjhaSRlWvzsOP4Lw58McDN8g7c8e3E9isoQdQPokVK47ojHEqOWGWn5PijkAx4yB+Jth69iZoYqQdQFQMq0mHJd79yl69Y7r7+afbSwSAYx8vMrHjcjiWoQNQMUZ77/5Blr9q+H2a8/TtHg0UOYW1xiTYYh/PxyVYiaKlTKtPjSHfGeH7YtM2xm5xeXaPDoIbinUkx+MY7Lt+6gozUGXynPMKMiyK9M5h7fPYZMRm0MoY1aZ84To1Y4YmZ9z6f2aAQTt6cZNOCeTiFqhjDxyzTCISH8/LJnmNFEvO3IlVwSQ+jKaDj66VZAyrRw3RHv3KXrVu7Ph9kfp+5Re7QZvgqYMDgezC/gvdd6MfRyN97//BsIg4MIUEoXRHOsyftn6acW7Huz8+9WtWeAHinFlOt6+0+esfp7X8pe+ChF8vw4Jm5Ps47WGAp+AM4YVtcKYETgnIETQWso4ow0MU/73ruz+3QGGNtbEUqZFr+7rtc5bFvNzzyX/eG3eyTPj8M9lWJv9XbjwfwCDEZQSsFsEhAGByeC0lDEOEBMKT9/fNYduwgAcEg9cQ3sKfMmA0prAIDWUIxxgJEO1gqD9786e61HSjHlOB4APBFAtcw7WmO4fOsOouEQhl7pxtVf/4DSABGg1cbMN82da8UIi2PvWgM1Zb6LObBLI6o5813Mq0ZQv8wrm1cEaGTm27WjBhqdedUVKD5wYNi2RNgsyRwam7092Mhc6/VWqva47GUB+vps46breAeGbYuHmrKBHzQk8/IAySS/mXH8g9IeYEYoC6UIKoBPqHvm20VIfsuRORHEP3T6mWHeUF7Bh1IM9N8ryhhhdc2rS+Y7AaAJ9hh1zqFdwLjAQ6bl51c8AkTJjUR1ybwMwOZRw7ZZfI5neSiS8PPLHoHEjifqNPOiisusi9uk3PzdY0F+ZdIwo0JDlw5aZ/OtAIDjrG+Turp07nEZiAaYlwJUg9C6QJxRvc2BSl/D4q51ZobibUeuGJHmN/xCvqC81eP33bOT9TKvLttm0JoAUHz0s+8OfvDpCWC9WzbWeKv0tr/bKv94jdRGr2iM+b+BGNn9niizAwAAAABJRU5ErkJggg==', '64x64.png': 'iVBORw0KGgoAAAANSUhEUgAAAEAAAABACAYAAACqaXHeAAAB10lEQVR4nO2a0W3DMAxEr10m3SydokE6RbtZO03y5cBQI5OUSOmI6n0agcV7EHy2Y2CxWCwWuTidrzevc716nWgUW3gvCakElKE9JKQRUAvbKyGFAClkjwR6AdpwrRKoBZzO19vP14fp99Y1aAXsw0dKoBSwhXh7/3wci5JAJ6AcPloClYDa0JESaARIw0ZJoBCg3a4REqYLsF61vSVMFWDt+Y1Nwl6Gdr3y2It5dSfK8NYwLfx+X/7knbIDenu+hWfhgQkCvHreQi08MFiAd89rOAoPDBQQ1fNHSOGBQQKie/4ZmvDAAAGjen6PNjwQLGB0zwO28EDgfQBLz0uE7ACmnpdwF8DW8xKuAhh7XsJNAGvPS7gIYO55iW4B7D0v0SUgQ89LNJ8sS89LNO2ATD0vYRaQreclTAIy9ryEWkDWnpdQCcjc8xKigOw9L3EooPWjA6ael6gu5vkpmpbR4YHKDvgv4YGKgNHDzAoPHFwDRg01MzwgXASjh5sdHlDUYNSQDOEB5Y2Q97As4QHDrbDX0EzhAePDUO/wbOGBhsfh1hCM4YHGFyLWMKzhgY53gtpQzOGBzpeiUjj28IDDa/FayAzhAac/RsqwWcK7M+MpcrFYLHq4A4ZfPdI1rh9MAAAAAElFTkSuQmCC'}, 'Eskala': {'16x16.png': 'iVBORw0KGgoAAAANSUhEUgAAABAAAAAQCAYAAAAf8/9hAAAC4klEQVR4nGVTS2hdVRRd+5xzP+++vJe0sY0xnYhKOijSjyAUJfgfdOKHRIMitAXbUqR+KqhYXwwUFc0THFmRWhyITRHEOhETOrEFwVnrp4U40da2oZ+8l9x77ufc5eAlaWzXbH/WOuuw9wZuAglhY8jckp8c1mxA3ZxfCeHksF4KLn+48Z7ZiS1HZie2/PjvR5sf/p8QIcskACAgAhAALh7c0OeFwR4HvloLTL0oidwRjvyycNLsf+PXM0tORUDpkIXfN7ZF99cv7DOQfZVA97WSAkVJ13lKVE+kJc7KDMBXV+GNDb7+y3mSIo0G1NjaOwbi7LZvou7a1ktXLZwrU0B8kRtWSzIHRA/0VtR8a362K7v89Fjy0ikhIPftfmf0sfqF298fOLl+rqzu1MZTc3FOERIUIVhWQ0/7igjt9Z+mvE3ffRE8FaFXf6IEYLv0Nhy1946v+31H+7e499mucuFoLVRS8Y3yjJLeLl+HRXyqsPLikz3NqWbfK/sXVPjMsZERZzo/xHxV5dUowGujfz8+k+Q4ODP49bEo4JtW0M92q/n82k9PXxf/QLfJH6wjhlX4EwBMZwrUJcHC2rTm6bvqgXd4/V8v/Hwnz7/93ObalclVD+1frZKJVWKRxjZjJfLIDlcBgJTk4khNkRfMbZKtqZkH/smil3/wtz6ybnUw6mySp4ktAdEiIhAplwWoJegYoYOIANB5mpVamERMaRdiB0BEREFYknAgKysdzIAUHQQBSQeCEChQpISCCPTinhfaeJ4XhlogfywKUM4eeu9IYduPkm7ahJGGUoYdN+zw6CCAX+s2BM4l167sDHuyvSDFAEKAcu5zmQYwPbh7fAcE416lOpC2WxpC+tWaLuLY5qn9IMmTj6d2jcwtLZhauiMMD2uQcvazdw/TuY15Mt8EmQjhp61rx+mw6fj2bQemdo3MDTVO3HKtyxhqNJaLd29/a80Th77tv1E7YUDKyv7/AB1bXVaA2mLGAAAAAElFTkSuQmCC', '32x32.png': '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', '64x64.png': 'iVBORw0KGgoAAAANSUhEUgAAAEAAAABACAYAAACqaXHeAAACBUlEQVR4nO2ZzVXFIBCFJx6rSAPurcONTWgH2Xrc2sGzCTfWkb0N2Iaurgc5kAwwP6B82/cC3MsFwoRoMplMHPl8uf3y7H/x6jglfN128/GYd8iZcUsjzDqqibqFEVfaHRDVr3OL/UHVYUkBWmlQaVRz5qSNEG3M8kiTMkKkEc+zvNWIpoe9X2JCao2oeqgn4TGlRhQfgz2LJyofH9ut3oWn4KTh9A8jCo85MiL7w18QHpMyYiaA28iIRnD2gOwpcPP4/Evwuu2Lx329htRY717fkhN4fdQQTPi4PP00tm770nMauMIB6z1ghDSUzHrIYQJCcmkg6u8uwBEO2AaAXoxoFQ6KDQBeRkgJB80lsXh/INLZI3JttognakhASCoNRDKJyBnZKhyIGACOjJCqCksJBypV4dZloRX3FKIJCKlZFtpxT6FmAOAY4SEcqBsAzowIsRAOTL4MhaT2hxBL8USGCQhJpcFaODBPQG9MA7wH4M00wHsA3kwDvAfgzTTAewDeTAO8B+BN9i6A9/Szy8sIvD/cZwsxpwmIr6+jcSSeiHkbHDENZ8JB0XV4BCO4wkFVPaBHI0qFg6ZToJf9oVY8kUBFyDMNLcKBWEnM0ggJ4UD8RUh7WUiKJ1IqimqkQVo4UK0KSxihJRyYlMVrjNAWDkwvQ9z9wUq8K3EavD6MTCb/nG917yPaPF/IZgAAAABJRU5ErkJggg=='}, 'Planos': {'16x16.png': 'iVBORw0KGgoAAAANSUhEUgAAABAAAAAQCAYAAAAf8/9hAAACHElEQVR4nKWTv2sUURDHvzNvf9zu5UwQUQgi+CNB0gZFECKohVhpkb/gICGxttIQ72xEwUYbjzSmEju7dHZeFSRNEBIUREgkSMDs3l5235ux8HJ3ciYITje8mc/7fufNA/4zCIuLjFpNLs7VJ8H+E3VFpKoEKA0WkzNBqEWeLW28qi1jetp4k1tbZhUQFVSJnFHVZwTxBez6m1XAzLAi7iqB7wNYxsSEel06wdo8X91cqr87SvL4zEJCZKYO8i5AVT1jvHRstn7bj6K5opVaIuLf0lU4jIzdz5oKXQORGQCAyKlInJUr72Nka5nbt8BQ5zBB4EUmb2urFGEKqnrQxv8w6COjp0DVEGgvTlvXiji+5xlriWzHQihsyIQRPgD8UQk0CCByojK80VhYAbBy2I3jM/U7RNK10AMIGIT2hZnH54Mouuyy1CoJAQApK5Vio0XyVZwWwF8VKLHCEuQkMy4JwRKYAUBIhFXZCQJS7IB7O9a3B2RVpfKp8agJoHmYhbHZ2l3ue4UugGHNd1f6oS9Hb+R8Zn43yQvD8Jxocmp4e55mt1uAAoocBBkAODXBiOdGH365/vncMft037atDx+Firz+dqtytjpUMZKIYT4hKuUuYHX3pgANgLDie+b5m73xK/ZnZ3qdCMiFvrEEEzry/ZCK9lsAwPo6/fHjTlcXj4+UA7+MBCmGUAaQIkErD3qb5we6+eLBzkH+C9aY7XfnKt9dAAAAAElFTkSuQmCC', '32x32.png': 'iVBORw0KGgoAAAANSUhEUgAAACAAAAAgCAYAAABzenr0AAADnElEQVR4nO2Xz4sbZRjHv88778xOsmlMarXUpoi4NFDwlFO91Kut17l48FAkUS+yB3UPlslQL2UPPXhqwNJ7+geUrSClBwXJRaF0sXhx3VAEk+5sks38eB8PMW5+zWQmLYLgFwaSeV+e7+d93ud9530Ji0WValUClYjm9Gp1vlVoNsMXFnAl2baYfUUL/jNsW5afys/BTIB6Lk8FKN1c173Dg++ffHP9PmxbwHH+CToNYNti48+Tuhh27hr54nukSYBmGdOLwwBBzw2DwLv8pOHch2WJ8XTIiX4Ex1Gq+oWpIXPFd7sDMG+D4K1sTBDEUGC8redPXlYHnXcA7FSKRdEC5gAAAHqgFCT1ANBuo26vaj6p87X6Jkn5riB2Z9vmAAAABAEAb328VTTCNw73sa+nMdTW83y6d0ADCZEJ2kOXkANADMwV4WKAv+UNw+Dn2zUfgJ8GAAD2Jn6Xa/XISo4GYFDXU6pSvaW7aG8JTRhKJVsRxFCamRPqyH34uOHsMM2PfDkAAP0VpfZ7+/oJEl+SphuCkgGwUiApwSxuANiBWgWAwOvPpNy97biatVlAqYTpxC6jyKKU645CEYL0ABPaa94cJHc+1puXLi2NH5maf0uJMlCyNjOppwAlDLEHPHgQmf54AAb1XgqCM1U7myXR0XzPYHUqkTUrBZnV0HELNwBsMUf7xGbA/0OIUvY1z+X2Vxz6qZYhB4EgUg8BACL6ixa7CgqGEK1GzQdwPZFzDFB6gAmdqdrZNIbjrRhoo9Vo9OP6JgJoN5zYIIuUtFz/34r/G1vxbxduDlEHx/Uhmm+/aFnaD0tiJ9qKyYEiAsc9467HD9OvxeLS+DEZYOp6ryq+VdF/72BrTbLhqWliBcAQgB/y8NA8vX3+03tDZtAIiABUlw4udgqedvOMjG+gq18zpKZTyFOHZGZA1wieCr2DQfA1AK9ePz5pDzqdcUZWASAuZR4zffBTn23kUIiugXwGOFsbHdsc57jfo2bTBxB7uYgCYICRK2YK5aufSWpthHhUjC3C8tUfzdl3xpomvWEYMMMEs1q0H8wCEF4+BTw7ImEY2dCnX0hfo/LZNgHtOH8AuTlATwEYnacFB4FgxXN3w+n5sSwNzaba+Mi+ogvzjgo9E/w8hxYGkwiFlKR8/zsKzPd3z/V7cBwGRlMVWSAXrE9y4YnXSTP7HB71V76faWaWw/VztLv94fhSQmPzaC24xb4gzQ3kL7PHnP5f1bTAAAAAAElFTkSuQmCC', '64x64.png': 'iVBORw0KGgoAAAANSUhEUgAAAEAAAABACAYAAACqaXHeAAABBElEQVR4nO2bsQ0CMRAEDaIKGiCnKTogRaR0QFPkNPBtQESChOSzDg/H7uSPxqMzfwS0ZowxwqyiD+wO58c3RDK5X0/d51pHPrjC4VuLeXYHqHL4F72+oQn4RzajD0bu2SxGplR+AhyAFqBxAFqAxgFoAZrhPeAdYlPM2EXkJ0A+QNoV+MXVuAf5CXAAWoDGAWgBGgegBWi8CmeIVEY+gFdhWoDGAWgBGgegBWgcgBag8SqcIVIZ+QBehWkBGgegBWgcgBagkQ+Q9hpcLvuUTXB7vE19ncpPgHyAtCswe3SzkJ8AB6AFaIa/A6r9geIT8hPQHaDa7/1e39AEVIlQxdMYw/MEc5QxxbRKlK8AAAAASUVORK5CYII='}, 'Config': {'16x16.png': 'iVBORw0KGgoAAAANSUhEUgAAABAAAAAQCAYAAAAf8/9hAAAC9ElEQVR4nGVTTWhUVxT+zr3vzXsvMzE26qIjEiiYsQl0U+KiQlOh3XdjFIKCg2ZEWn8oKm2p9z0FaShFbdqmqX8gKmhwpRXBjSK6KIRqiyShcaGLRig0yWTezHvz7r2ni1QZm7M7nO/7OD/fISwLJqiQSvW2PFeTg9L12jhpnJ9a6H2KnieMKLKtaLGM3x9KRJGd/ubIIjF/If22I0ZiJcYHDGaLEgC1wl9LwEwg4rf3HusFy63GZJ8I6fggcQXEV6d++PJOC49fF9hyTWJ8wHTviQ4Ikl/LIO+xyQAGSDqwugmrs7PG0Z/NdKKGKGSAeGkEpRyMD5juIXXADQonSUpP16tPKKl9J9LaCR1XH7DWcILCLpGKcwDQr0IJML3qoKeiegw5j4XjSJNlZ97K/b3v9shI+rJeqhyvkKDTIud5phmXp0fDCwBApfKhdr+9KBuN6mG3sOJzHVcnp8ZULwE8eaJvsM3Buq7Dvw4DxKUhddFp7xzManP3A7/j4/n5eTjkFg42bbqPAMFGs0P6NgH8dLhvcI3Pl/KexLPhvrVddbU/98Je181kOxgbk6w+4/v0SFhGp/T8VQA6wExEFEMpActdeU/CWIYAupeOLmKwBUCe9INVAK0Vwtofs0ZjM4DLJB3OrPgAUWRP/bX62+cL5vu5hv1lor5yJ6LIao0PRS6wRPjdpOlmttjxaokbdkf95Pt32eqMdfbp9Fg41mqR9RW1UZK8KYPCGtOohlM/hdGSD5QS784W5cTPlax7KDzntneUdbxoQLjkcXaDSCymhj6yJMpuvtCZxYt/pIl9f7VXjCfm3rDU6v93aoUgjZPz0vMHyHFhmwlgLYTnAwzYZjqhbbb9z9Gjk1BKIIpsi5WZAGIAKO05VoYQ22DMeyDhkhCPALqlF2ZPzlweqb4kL/8FgP4Tsj1qS07P9v7j5lfkdRJvmh796iFAgDoqWj/y/wIAmPpVKGtJkK/NJ9dFzu8wSbr3zaL97d5dAPci3Yr+F8qeVfUX5UxoAAAAAElFTkSuQmCC', '32x32.png': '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', '64x64.png': 'iVBORw0KGgoAAAANSUhEUgAAAEAAAABACAYAAACqaXHeAAABzklEQVR4nO1bwZHCMAx0bqiCBvjTFB3wzfClgzTFPw3QRu4Fw+RILNm7km+sfd4k0motW0LOpRToG4O1w9PltuSemafRjNePlaNWEQJ4E/BGCOBNwBshgDcBb9DrraTu58DsC2iGEYGvwRACbpAR+BpIIaBngEXwaD8wAayCR/urTiXrwL+hZktUZUALwadUxyP6gNIXa1TfS1mW3S0UCVBCsoSchR86KUTNZvqkngGohoXZCqsE0KwEmrTGnoYnJQNYK8awKxZAqip7oiu1L+XbfR9wQBrTrP7zfv6zQsfrQ/T+PI0Dqgt1yYBvwe/9nYl3Blj19bkgn/fzIs2EHHIxzdM4wDJAkv7SFZY8hzpszbaANr2ttkP3VSAE8CbgjRDAypG2tKFKYQ6mU2FpUJLnUH3LuxHK1VWUw+P1MeyVOOTKS3oFlzNgK0irtP8E9MfQ6XJbpB1aTbBN3gz9V4gFQA8iSoEezFAygCUCw65KANZgEm2vmbE4SgTmtoqbIa2DF7q+G3yhlevxlMonRNEH1Lxs+Vn7Hmp4wALw2A6IBTCdCiPR5FTYSgSkn/hSFG1wjW6/Fd5C/NNUYwgBvAl4IwTwJuCNEMCbQMAZvxgo4dO/AgmFAAAAAElFTkSuQmCC'}}

ICON_DATA['Knife'] = {'16x16.png': 'iVBORw0KGgoAAAANSUhEUgAAABAAAAAQCAYAAAAf8/9hAAAC1klEQVR4nJVTTYgcRRh9X/VvVU9v0HgIG0EdTJb4EzHDsKuiExAUwaMzepHEg43oIojmmkpnj2ZPmYRlvXkwZpacRfaQ7C05THJQCcQkDHpICGzAzXZ1d3V3lYdkNcoeknf7Pt77eB+PB2wDKSV7lB0A0P/nTidxx+NlO/hcvkPkMAtbNU3Nzi0trHY6CY3HyzUAuyX452qSSAHAtmenD3985NthwMUPoeBnOOcjIVpnDn1z4lR7dvowAPuA+68DKSVL09R8NH98MRRRj4uoo8v8IYMWfsCRq+xKobLzPw6Pfr2lcQHgAsAG8wufBmHQ4yLq5CrTea48lxGIAF1biMZUoRCvGlN7H86n8xdglgAYtz8aOfj5tykvduZEa6pTqEzrsvAPvPg89u1tgxjh2vUJLv/6uw9YHcU7XqrqurP7zr24PxptsJXBoKHAmfMD/m6ly1rlynvlhTZ6b86hNA6UJrzxWhfd/TNQSnlVWdZhwN+rwF9fGQwaBmvvP2qNb2EdlxH27W3jz1vriC4ewRMXv8Tkj9uY2dNG6Lsw1jjWWp8xIiklY6BjRI71wBhZCxABBIIxFq4p4NkCxhgQEQiAtQAIjDkseBBjakyNGrCaETW6trh2Y4Jndj+Fu91F3OqexHPPTuP6zQlyXcNhZAhUGtOoNE0N9Ucjxzt/eQp+vLjjyZ2f5NmmrnTpd/fPYGZPGyDCjZsTXLpyFcz1tWi1/L/W17+vMv3VnaexQQDQk9Ldtc4+C0KeRK2pl5XarHKl3NB3QQByXSPkvBZRy9u8t3G1KovTt3eapbU0rRkAHATM2aEc6qJYzVU2FqLlxXFMrs+J+ZziOKYoir08y36py/Kns0M5PAiY/3QhSaRYXk5V/4ujhziP37LWfEBE7v2ATAPGRoVSl1ZOH/tui7t9mZLEHY/H6M++/zaIcQJY09Tq3NLCaq8nsbaWNg+XaVs8Tp3/BuVmRgH691qxAAAAAElFTkSuQmCC', '32x32.png': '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', '64x64.png': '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'}

ICON_DATA['Stickers'] = {'16x16.png': 'iVBORw0KGgoAAAANSUhEUgAAABAAAAAQCAYAAAAf8/9hAAAAp0lEQVR4nGNgGPKAEcaYVyP6n5DipJbXjOhiLMic8HBdrBqNEn5DLWH4j24IEyFbYZoZGBgYOrdrYLgUwwBkDcQADAPOLWBFMeTcAlYUdni4LoorWBiIAMiGMDDAwury/6SW14xwFyS1vGZcufIyVlegg5UrL8NjBCNa5tWI/scVG+iaGRiwhAGySwhpxgvm1Yj+/3rZCY6JSWg4DSFLM7IhZGsmBgAAfG1Q3wSNnSMAAAAASUVORK5CYII=', '32x32.png': 'iVBORw0KGgoAAAANSUhEUgAAACAAAAAgCAYAAABzenr0AAAA+klEQVR4nO3WvQ2DMBAF4CNKRvAYNIyQJdwi5qBkDkTrZdJ4DOpUFE4RERmwfXdwiCJ+EhJYyO+TLX4AcnL+PYV/0bfKSUzadGOB3/XNfT2gdSlAsI6KuAm0baJ1SV5NUUBVT1DVEwshBpiL/XMKQgTgl3MRKCA0OTcpRBIwl2OI1/BAx2KIJMCfhIMIgWIIdAu4iFh5DLEANN1YGGMPIbAYYxdvys0KnIlYlwcBZyFC5VEABYHtNaUcYPU1DKVvlTvygUqVAxCegthKSJSTAHsRlHIygIuglrMAVASnnA3AENzyQ+lb5d72+Tuk/id3IS4p9xGXledI5AO3+K7l45O4jAAAAABJRU5ErkJggg==', '64x64.png': 'iVBORw0KGgoAAAANSUhEUgAAAEAAAABACAYAAACqaXHeAAAB0ElEQVR4nO2azU3DQBCFH0iUQBlcaCbXiDo4UgfimmZyoQxKyAFOQZbj9e78vNldZT4pUpRYjt/ncWzPGEiSJEmSJEmS5B55KH3x+f78G7khe7x9/BS308oja8WeMHdGtQIOhxfWbzdxOn3/v2dUwvAVsNwBjEoYXgDAlTCFAIAnYUgBr8fLzQvgSBhOwDVs6XNvCUMJKIVff+8pYRgBtfDr5bwkDCNAg4cEk4DWvcbEKkEt4Bp+dgkqAevQM0tQCTh/Pd18ZpWwtU7pchoJ6kOgh4QWSVIJpj/BSAmtFQLIJLjcDm+Flmwwi5Zb6WoFLFdSglEJHrRUQlHA0tisEswVMLOE1k5S9RCYUYKkjdZ0FphJgrSH2HwanEGCpoEqug6wSmCeGrXdY/GFkFbCiOGBnQuhGsvzas/ZgXVuoL4UllYCA4+hieleoKcEr4mRuSXWQ4LnuMylJxgpwXtW6NYUjZDAGJS6doWZElhTYve2OEMCc0ROmQt4Spj2+QAPCezwAHkyZJEQER4IGI1pJESFB4JmgxIJkeGBwOFoi4To8EDwdHhPQo/wQIfx+JaEXuEBQz/AylafPjo80PEBiXXYHuGHYKRnkpMkSZLkzvgDRCBI0ZIWGQcAAAAASUVORK5CYII='}

def icon_folder(key):
    path = os.path.join(os.path.dirname(__file__), 'ldh_icons_v04' if key == 'Knife' else 'ldh_icons_v02', key)
    os.makedirs(path, exist_ok=True)
    for name, data in ICON_DATA[key].items():
        with open(os.path.join(path, name), 'wb') as f:
            f.write(base64.b64decode(data))
    return path

def scan_design(app):
    design = adsk.fusion.Design.cast(app.activeProduct)
    if not design:
        return 'Abre un documento de diseno 3D.'
    root = design.rootComponent
    rows = []
    errors = []
    def read(body, location, parent_visible=True):
        try:
            visible = bool(parent_visible and body.isVisible)
            dims = None
            try:
                box = body.orientedMinimumBoundingBox
                dims = tuple(sorted((round(box.length*10, 2), round(box.width*10, 2), round(box.height*10, 2)), reverse=True))
            except Exception:
                pass
            material = body.material.name if body.material else 'Sin material'
            sheet = bool(body.isSheetMetal)
            solid = bool(body.isSolid)
            volume = round(body.volume*1000, 2) if solid else 0
            faces = body.faces.count
            rows.append((location, body.name, visible, dims, material, sheet, solid, volume, faces))
        except Exception as exc:
            errors.append(location + ' / ' + str(exc))
    for body in root.bRepBodies:
        read(body, 'Raiz')
    for occ in root.allOccurrences:
        try:
            for body in occ.bRepBodies:
                read(body, occ.fullPathName, occ.isVisible)
        except Exception as exc:
            errors.append(str(exc))
    visible = [r for r in rows if r[2]]
    groups = Counter((r[3], r[4], r[5], r[6], r[7], r[8]) for r in visible if r[3] is not None)
    lines = ['Cuerpos BRep: %s | Visibles: %s | Ocultos: %s' % (len(rows), len(visible), len(rows)-len(visible)), 'Chapa nativa visible: %s | Incidencias: %s' % (sum(r[5] for r in visible),len(errors)), '', 'ENVOLVENTES ORIENTADAS (mm), no longitudes de corte certificadas:', '']
    for loc,name,vis,dims,mat,sheet,solid,vol,faces in rows:
        dim = ' x '.join(str(x) for x in dims) if dims is not None else 'No disponible'
        lines.append(('VISIBLE' if vis else 'OCULTO') + ' | ' + name + ' | ' + loc)
        lines.append('  ' + dim + ' | ' + mat + (' | Chapa nativa' if sheet else '') + (' | Superficie' if not solid else '') + ' | Vol. ' + str(vol) + ' mm3')
    lines += ['', 'POSIBLES REPETICIONES (solo coincidencia de medidas, material, volumen y caras):']
    repeated = [(k,n) for k,n in groups.items() if n>1]
    if not repeated: lines.append('No detectadas.')
    for k,n in repeated: lines.append(str(n) + ' cuerpos | ' + ' x '.join(map(str,k[0])) + ' mm | ' + k[1])
    if errors: lines += ['', 'INCIDENCIAS:'] + errors
    lines += ['', 'No se ha enviado nada. Un cuerpo unido puede contener varias piezas; no se deducen perfiles ni espesores de pared de la envolvente.']
    return '\n'.join(lines)

import json, math, re, urllib.request, urllib.error, unicodedata, colorsys
from collections import defaultdict
from decimal import Decimal, InvalidOperation

# Same Firebase web-client authentication as LDH Configuracion. No admin credentials.
API_KEY = 'AIzaSyBxTFd-DpvcohDVNOx2UqIOY-4BjJ212RA'
STOCK_URL = 'https://firestore.googleapis.com/v1/projects/gestion-taller-stock/databases/(default)/documents/taller_data/stock'
STOCK_KEY = 'ldh_v2_company_stock_v1'

def http_json(url, payload=None, token=None):
    headers = {'Accept':'application/json'}
    if token: headers['Authorization'] = 'Bearer ' + token
    if payload is not None: headers['Content-Type']='application/json'
    req=urllib.request.Request(url, data=None if payload is None else json.dumps(payload).encode('utf-8'), headers=headers)
    with urllib.request.urlopen(req, timeout=8) as response:
        return json.load(response)

def fields(doc):
    def decode(v):
        if 'mapValue' in v: return {k:decode(x) for k,x in v['mapValue'].get('fields',{}).items()}
        if 'arrayValue' in v: return [decode(x) for x in v['arrayValue'].get('values',[])]
        for k in ('stringValue','integerValue','doubleValue','booleanValue','timestampValue','nullValue'):
            if k in v: return int(v[k]) if k=='integerValue' else v[k]
        return None
    return {k:decode(v) for k,v in doc.get('fields',{}).items()}

def unpack(v):
    return json.loads(v) if isinstance(v,str) else v

# Stock schema identifiers belong to LDH, not the add-in release.
STOCK_RECONCILIATION_FIELD = 'stockReconciliationV140'
STOCK_HIDDEN_FIELD = 'hiddenFromConceptPickerV140'

def catalog_text(value):
    return ' '.join(norm(value or '').split())

def catalog_name(value):
    name=catalog_text(value).replace('×','x')
    name=re.sub(r'\s*x\s*','x',name).replace('ø','diam ')
    return catalog_text(re.sub(r'^perfil\s+','',name))

def catalog_key(material):
    return (catalog_text(commercial_category(material)),catalog_text(material['family']),
            catalog_name(material['name']),catalog_text(material['unit']))

def catalog_rows(db):
    if not (db.get(STOCK_RECONCILIATION_FIELD) or {}).get('appliedAt'):
        raise ValueError('Stock principal no conciliado: catalogo no verificable segun Configuracion.')
    mats={str(m.get('id') or m.get('materialId') or m.get('matId')):m for m in db.get('materials',[]) if isinstance(m,dict)}
    rows=[]
    for sr in db.get('stock',[]):
        mid=str(sr.get('materialId') or sr.get('matId') or sr.get('id') or '').strip()
        m=mats.get(mid,{})
        name=str(m.get('name') or m.get('nombre') or sr.get('name') or sr.get('material') or sr.get('matName') or '').strip()
        family=str(m.get('family') or m.get('familia') or m.get('grp') or sr.get('family') or sr.get('familia') or sr.get('grp') or 'Sin familia').strip()
        kind=str(m.get('type') or m.get('tipo') or sr.get('type') or sr.get('tipo') or '').strip()
        if not mid or not name: continue
        if family.lower().strip()=='hierro' and kind.lower().strip()=='hierro': continue
        was_zero_at_reconciliation=sr.get(STOCK_HIDDEN_FIELD) is True
        material={
            'id':mid,'name':name,'family':family,'type':kind,
            'source_category':str(m.get('cat') or m.get('category') or m.get('categoria') or sr.get('cat') or sr.get('category') or sr.get('categoria') or ''),
            'unit':str(m.get('unit') or m.get('unidad') or sr.get('unit') or sr.get('unidad') or 'und').strip()
        }
        rows.append((was_zero_at_reconciliation,material))
    out={}
    # V140 marked rows with zero physical balance, including valid materials.
    # Keep every current stock row and use the old flag only to rank duplicate IDs.
    for _,material in sorted(rows,key=lambda row:row[0]):
        canonical=out.setdefault(catalog_key(material),{**material,'alias_ids':[]})
        if material['id'] not in canonical['alias_ids']:
            canonical['alias_ids'].append(material['id'])
    if not out: raise ValueError('El catalogo vigente esta vacio o no es verificable.')
    return sorted(out.values(),key=lambda m:(m['family'].lower(),m['name'].lower(),m['id']))

def read_catalog():
    auth=http_json('https://identitytoolkit.googleapis.com/v1/accounts:signUp?key='+API_KEY,{'returnSecureToken':True})
    token=auth['idToken']
    doc=http_json(STOCK_URL,token=token); meta=fields(doc)
    total=int(meta.get('totalChunks') or 0)
    if total<0 or total>100: raise ValueError('Numero de bloques no valido.')
    if total:
        package=json.loads(''.join(fields(http_json(STOCK_URL+'/chunks/'+str(i),token=token))['part'] for i in range(total)))
    else: package=meta
    raw=unpack(package.get(STOCK_KEY) or package.get('payload') or package.get('data') or package.get('stock'))
    if isinstance(raw,dict) and STOCK_KEY in raw: raw=unpack(raw[STOCK_KEY])
    if not isinstance(raw,dict): raise ValueError('Formato de Stock no reconocido.')
    # Detect a publication change during the read; never link an inconsistent snapshot.
    if http_json(STOCK_URL,token=token).get('updateTime')!=doc.get('updateTime'): raise ValueError('Stock se actualizo durante la consulta; vuelve a intentarlo.')
    return catalog_rows(raw)

def number_text(x): return format(Decimal(str(round(float(x),3))).normalize(),'f')
def norm(s): return ''.join(c for c in unicodedata.normalize('NFKD',str(s).lower()) if not unicodedata.combining(c))
def material_section(material):
    """Commercial thickness is not a geometric dimension for round tubes."""
    name=norm(material['name']).replace('×','x').replace(',','.')
    m=re.search(r'(?:[ø⌀φϕ∅]|\bdiam(?:etro)?\.?|\bredondo|\bvarilla)\s*(?:lisa\s*|maciz[oa]\s*)?(?:[ø⌀φϕ∅]\s*)?(\d+(?:\.\d+)?)(?![\d.])',name)
    if m: return ('round',float(m[1]),0.0)
    m=re.search(r'(?<![\d.])(\d+(?:\.\d+)?)\s*x\s*(\d+(?:\.\d+)?)(?:\s*x\s*(\d+(?:\.\d+)?))?',name)
    if not m: return None
    a,b=float(m[1]),float(m[2])
    # Ambiguous two-number entries with a fractional or thin second value
    # are not safe automatic rectangular sections unless explicitly flat bar.
    if m[3] is None and min(a,b)<5 and 'pletina' not in name and 'pletina' not in norm(material.get('family','')):
        return None
    return ('rect',max(a,b),min(a,b))

def matching(material, shape, a, b=0):
    sec=material_section(material)
    if not sec or sec[0]!=shape: return False
    if shape=='round': return abs(sec[1]-a)<=0.200000001
    return all(abs(x-y)<=0.200000001 for x,y in zip(sec[1:],sorted([a,b],reverse=True)))

def geometry(body, profile_sections=()):
    if not body.isSolid or body.isSheetMetal: return None
    box=body.orientedMinimumBoundingBox
    l,a,b=sorted([box.length*10,box.width*10,box.height*10],reverse=True)
    if b<=0: return None
    long_enough=l>=a*1.5
    vol=body.volume*1000
    # Only simple straight solid prisms: no inference of wall thickness.
    planes=0; cylinders=[]; other=0
    for face in body.faces:
        g=face.geometry
        p=adsk.core.Plane.cast(g); c=adsk.core.Cylinder.cast(g)
        if p: planes+=1
        elif c: cylinders.append(c.radius*20)
        else: other+=1
    if planes==6 and not cylinders and not other and abs(vol-l*a*b)/(l*a*b)<0.002:
        if long_enough: return ('rect',a,b,l)
        # A short cut can have its length along any of the three box axes.
        # Only count it when the catalog supports one unambiguous section.
        dimensions={(a,b,l),(l,b,a),(l,a,b)}
        matches=[(w,h,length) for w,h,length in dimensions
                 if any(abs(w-W)<0.2 and abs(h-H)<0.2 for W,H in profile_sections)]
        if len(matches)==1:
            w,h,length=matches[0]
            return ('rect',w,h,length)
    if long_enough and planes==2 and cylinders and not other and max(cylinders)-min(cylinders)<0.1:
        d=cylinders[0]; expected=math.pi*d*d*l/4
        if abs(a-d)<0.2 and abs(b-d)<0.2 and expected>0 and abs(vol-expected)/expected<0.003:
            return ('round',d,0,l)
    return None

def design_bodies(app):
    d=adsk.fusion.Design.cast(app.activeProduct)
    if not d: raise ValueError('Abre un diseno 3D.')
    root=d.rootComponent
    rows=[]
    def add(body,path,parent=True):
        visible=bool(parent and body.isVisible)
        if visible:
            try: visible=body.visibleOpacity>0
            except AttributeError: pass
        rows.append((body,visible,path))
    for body in root.bRepBodies: add(body,body.name)
    for occ in root.allOccurrences:
        visible=bool(occ.isVisible)
        for body in occ.bRepBodies: add(body,occ.fullPathName+' / '+body.name,visible)
    return rows

def xyz(p): return (p.x,p.y,p.z)
def dot(a,b): return sum(x*y for x,y in zip(a,b))
def canonical(v):
    v=tuple(v); n=math.sqrt(dot(v,v)); v=tuple(x/n for x in v)
    return tuple(-x for x in v) if next(x for x in v if abs(x)>1e-8)<0 else v

def exterior_radial_face(face, axis, origin):
    point=face.pointOnFace
    ok,normal=face.evaluator.getNormalAtPoint(point)
    if not ok: raise ValueError('Normal exterior no disponible')
    delta=sub3(xyz(point),origin)
    position=dot(delta,axis)
    radial=tuple(delta[i]-position*axis[i] for i in range(3))
    # The BRep evaluator normal points out of solid material. On the wall
    # of a drilled hole it points toward the axis, also for a through hole.
    return dot(xyz(normal),radial)>0

def folded_sheet_body(body):
    """Find an open folded section with matching flange and bend thickness."""
    if not body.isSolid: return None
    planes=[]; bends=[]
    for face in body.faces:
        geom=face.geometry
        cylinder=adsk.core.Cylinder.cast(geom)
        if cylinder:
            bends.append((face,cylinder))
            continue
        plane=adsk.core.Plane.cast(geom)
        if not plane: return None
        planes.append((face,plane))
    if len(bends)<2: return None
    axis=canonical(xyz(bends[0][1].axis))
    if any(abs(dot(axis,canonical(xyz(c.axis))))<0.99999 for _,c in bends): return None
    caps=[]; sides=[]
    for face,plane in planes:
        normal=canonical(xyz(plane.normal))
        angle=abs(dot(axis,normal))
        if angle>0.99999:
            if face.loops.count!=1: return None
            caps.append((dot(xyz(plane.origin),axis)*10,face.area*100))
        elif angle<0.0001:
            points=[tuple(x*10 for x in xyz(v.geometry)) for v in face.vertices]
            sides.append((normal,dot(xyz(plane.origin),normal)*10,points))
        else: return None
    if len(caps)!=2: return None
    length=abs(caps[0][0]-caps[1][0])
    volume=body.volume*1000
    if length<=0.2 or any(abs(area*length-volume)>max(0.5,volume*0.005) for _,area in caps): return None
    arcs=[]
    for face,cylinder in bends:
        radius=cylinder.radius*10
        if radius<=0: return None
        fraction=face.area*100/(2*math.pi*radius*length)
        if not 0.04<=fraction<=0.8: return None
        origin=xyz(cylinder.origin)
        offset=tuple((origin[i]-dot(origin,axis)*axis[i])*10 for i in range(3))
        arcs.append((radius,fraction,offset,exterior_radial_face(face,axis,origin)))
    for inner,angle,center,outside in arcs:
        if outside: continue
        for outer,other_angle,other_center,other_outside in arcs:
            thickness=outer-inner
            if not other_outside or thickness<0.2 or distance(center,other_center)>0.1 or abs(angle-other_angle)>0.02: continue
            for i,(normal,offset,points) in enumerate(sides):
                if not points: continue
                tangent=cross3(axis,normal)
                left=[dot(p,tangent) for p in points]
                for other_normal,other_offset,other_points in sides[i+1:]:
                    if not other_points or dot(normal,other_normal)<0.99999: continue
                    if abs(abs(other_offset-offset)-thickness)>0.1: continue
                    right=[dot(p,tangent) for p in other_points]
                    overlap=min(max(left),max(right))-max(min(left),min(right))
                    if overlap>=max(2*thickness,1.0): return round(thickness,2)
    return None

def face_evidence(app,body,visual=None):
    # Evidence only. A fused solid does not preserve the original cut list.
    # Cylindrical patches on the same axis/radius are merged only if touching.
    axes=defaultdict(list); sides=Counter(); errors=0
    for face in body.faces:
        try:
            g=face.geometry
            cyl=adsk.core.Cylinder.cast(g); plane=adsk.core.Plane.cast(g)
            if cyl:
                axis=canonical(xyz(cyl.axis)); o=xyz(cyl.origin)
                if not exterior_radial_face(face,axis,o): continue
                t=dot(o,axis); offset=tuple(o[i]-t*axis[i] for i in range(3))
                av=adsk.core.Vector3D.create(*axis)
                seed=(1,0,0) if abs(axis[0])<0.8 else (0,1,0)
                sv=adsk.core.Vector3D.create(*seed); width=av.crossProduct(sv); width.normalize()
                box=app.measureManager.getOrientedBoundingBox(face,av,width)
                if not box: raise ValueError('envolvente de cara no disponible')
                length=box.length*10; center=dot(xyz(box.centerPoint),axis)*10; dia=cyl.radius*20
                if length>=1.5*dia and dia>0:
                    key=(tuple(round(x,5) for x in axis),tuple(round(x*10,2) for x in offset),round(dia,2))
                    axes[key].append((center-length/2,center+length/2,face.area*100))
            elif plane:
                # Straight edges provide candidate face length and width, not section depth.
                lengths=[]
                for edge in face.edges:
                    if adsk.core.Line3D.cast(edge.geometry): lengths.append(round(edge.length*10,2))
                unique=sorted(set(lengths),reverse=True)
                if len(unique)==2 and unique[0]>=1.5*unique[1] and unique[1]>0:
                    expected=unique[0]*unique[1]
                    if abs(face.area*100-expected)/expected<0.005: sides[tuple(unique)]+=1
        except Exception: errors+=1
    full_runs={}
    for (axis,offset,dia),intervals in axes.items():
        merged=[]
        for lo,hi,area in sorted(intervals):
            if merged and lo<=merged[-1][1]+0.1:
                start,end,total_area=merged[-1]
                merged[-1]=(start,max(hi,end),total_area+area)
            else: merged.append((lo,hi,area))
        # A quarter-cylinder at the corner of a bent plate is not stock.
        # Combine coaxial split faces before measuring the surface coverage.
        verified=[(lo,hi) for lo,hi,area in merged if area>=0.65*math.pi*dia*(hi-lo)]
        if verified: full_runs[(axis,offset,dia)]=verified
    rounds=Counter()
    for (axis,offset,dia),intervals in full_runs.items():
        larger=[interval for (ax,off,D),spans in full_runs.items() if ax==axis and off==offset and D>dia+0.1 for interval in spans]
        for lo,hi in intervals:
            if any(start<=lo+0.1 and end>=hi-0.1 for start,end in larger): continue
            rounds[(dia,round(hi-lo,2))]+=1
            if visual is not None:
                visual.setdefault(dia,[]).append(tuple(tuple(offset[k]+axis[k]*t for k in range(3)) for t in (lo,hi)))
    return rounds,sides,errors

def joined_round_routes(body):
    """Recover a continuous round whose oblique transitions have elliptical faces."""
    stations=[]
    caps=defaultdict(list)
    links=defaultdict(set)

    def station(center):
        point=tuple(v*10 for v in xyz(center))
        for index,existing in enumerate(stations):
            if distance(point,existing)<=0.02: return index
        stations.append(point)
        return len(stations)-1

    for face in body.faces:
        ell=adsk.core.EllipticalCylinder.cast(face.geometry)
        if not ell: continue
        axis=canonical(xyz(ell.axis))
        if not exterior_radial_face(face,axis,xyz(ell.origin)): continue
        centers=set()
        circular_caps=[]
        for edge in face.edges:
            curve=edge.geometry
            circle=adsk.core.Circle3D.cast(curve)
            ellipse=adsk.core.Ellipse3D.cast(curve) or adsk.core.EllipticalArc3D.cast(curve)
            if circle and abs(edge.length-2*math.pi*circle.radius)<=0.001:
                node=station(circle.center)
                centers.add(node)
                circular_caps.append((node,circle.radius*20))
            elif ellipse:
                centers.add(station(ellipse.center))
        if len(centers)!=2: continue
        start,end=sorted(centers)
        delta=sub3(stations[end],stations[start])
        length=distance(stations[start],stations[end])
        if length<0.1 or abs(dot(delta,axis))/length<0.999: continue
        links[start].add(end)
        links[end].add(start)
        for node,diameter in circular_caps: caps[node].append(diameter)

    routes=[]
    pending=set(links)
    while pending:
        initial=min(pending)
        nodes={initial}
        visit=[initial]
        while visit:
            for other in links[visit.pop()]-nodes:
                nodes.add(other)
                visit.append(other)
        pending.difference_update(nodes)
        ends=sorted(node for node in nodes if len(links[node])==1)
        if len(ends)!=2 or any(len(links[node])>2 for node in nodes): continue
        if any(node in caps for node in nodes-set(ends)) or not all(caps[node] for node in ends): continue
        diameters=caps[ends[0]]+caps[ends[1]]
        if min(diameters)<=0 or max(diameters)-min(diameters)>0.05: continue
        segments=[]
        previous=None
        current=ends[0]
        while current!=ends[1]:
            next_node=next(node for node in links[current] if node!=previous)
            segments.append((stations[current],stations[next_node]))
            previous,current=current,next_node
        routes.append((round(diameters[0],2),round(sum(distance(*segment) for segment in segments),2),segments))
    return routes

def isolated_clipped_round(body):
    """One independent solid swept round, including a clipped terminal cap.
    Conservative: exterior elliptical walls, a nonbranching route, circular
    endpoint evidence and independent volume agreement. Never infer from box.
    """
    if not body.isSolid or body.isSheetMetal: return None
    nodes=[]; links=defaultdict(set); caps=defaultdict(list); sections=[]
    def station(p):
        for i,q in enumerate(nodes):
            if distance(p,q)<=0.02: return i
        nodes.append(p); return len(nodes)-1
    for face in body.faces:
        geom=face.geometry
        if adsk.core.Plane.cast(geom): continue
        ell=adsk.core.EllipticalCylinder.cast(geom)
        if not ell: return None
        axis=canonical(xyz(ell.axis)); origin=xyz(ell.origin)
        if not exterior_radial_face(face,axis,origin): return None
        major=ell.majorRadius*10; minor=ell.minorRadius*10
        if not 0<minor<=major: return None
        points=[]; circles=[]
        for edge in face.edges:
            curve=edge.geometry
            c=adsk.core.Circle3D.cast(curve) or adsk.core.Arc3D.cast(curve)
            if c:
                if abs(c.radius*10-major)>0.05: return None
                point=tuple(v*10 for v in xyz(c.center))
                normal=canonical(xyz(c.normal))
                if abs(dot(normal,axis))<0.7: return None
                circles.append((point,c.radius*20))
            else:
                e=adsk.core.Ellipse3D.cast(curve) or adsk.core.EllipticalArc3D.cast(curve)
                if not e: return None
                point=tuple(v*10 for v in xyz(e.center))
            if not any(distance(point,q)<=0.02 for q in points): points.append(point)
        # A terminal trimming plane can add a nearby elliptical edge; the
        # surviving circular arc identifies the original round end instead.
        points=[q for q in points if any(distance(q,c[0])<=0.02 for c in circles)
                or not any(distance(q,c[0])<=2*major for c in circles)]
        if len(points)!=2: return None
        delta=sub3(points[1],points[0]); length=distance(*points)
        if length<3*major or abs(dot(delta,axis))/length<0.999: return None
        # Both endpoints must lie on the elliptical cylinder axis.
        o=tuple(v*10 for v in origin)
        for point in points:
            v=sub3(point,o); radial=tuple(v[i]-dot(v,axis)*axis[i] for i in range(3))
            if math.sqrt(dot(radial,radial))>0.05: return None
        a,b=(station(q) for q in points)
        if b in links[a]: return None
        links[a].add(b); links[b].add(a)
        for point,dia in circles: caps[station(point)].append(dia)
        sections.append((major,minor,length))
    if len(sections)<2 or len(links)!=len(nodes): return None
    ends=[i for i in links if len(links[i])==1]
    if len(ends)!=2 or any(len(n)>2 for n in links.values()): return None
    if not all(caps[i] for i in ends) or any(i not in ends for i in caps): return None
    diameters=[2*a for a,b,l in sections]+[d for ds in caps.values() for d in ds]
    if max(diameters)-min(diameters)>0.05: return None
    expected=sum(math.pi*a*b*l for a,b,l in sections)
    if expected<=0 or abs(body.volume*1000-expected)>max(expected*.02,1): return None
    segments=[]; visited={ends[0]}; current=ends[0]
    while current!=ends[1]:
        nxt=list(links[current]-visited)
        if len(nxt)!=1: return None
        n=nxt[0]; segments.append((nodes[current],nodes[n])); visited.add(n); current=n
    if len(visited)!=len(nodes): return None
    return round(diameters[0],2),round(sum(distance(*seg) for seg in segments),2),segments


def cross3(a,b):
    return (a[1]*b[2]-a[2]*b[1],a[2]*b[0]-a[0]*b[2],a[0]*b[1]-a[1]*b[0])

def unit3(v):
    length=math.sqrt(dot(v,v))
    if length<1e-12: raise ValueError('Vector degenerado')
    return tuple(x/length for x in v)

def bend_arc(origin,axis,radius,minor,ends,area):
    """Find the directed centreline arc, accepting only full tube surface area.
    All lengths here are mm and areas mm2. Return arc length and visual chords.
    """
    if len(ends)!=2 or radius<=minor or minor<=0: return None
    u=unit3(tuple(ends[0][i]-origin[i] for i in range(3)))
    v=unit3(cross3(axis,u))
    end=tuple(ends[1][i]-origin[i] for i in range(3))
    theta=math.atan2(dot(end,v),dot(end,u))%(2*math.pi)
    if theta<1e-7: return None
    candidates=[theta,theta-2*math.pi]
    # A full-circumference toroidal face has area 2*pi*r*R*angle.
    target=area/(2*math.pi*minor*radius)
    angle=min(candidates,key=lambda x:abs(abs(x)-target))
    if abs(abs(angle)-target)>max(0.005,abs(angle)*0.01): return None
    steps=max(8,int(math.ceil(abs(angle)*radius/5)))
    steps=min(360,steps)
    points=[tuple(origin[k]+radius*(u[k]*math.cos(angle*i/steps)+v[k]*math.sin(angle*i/steps)) for k in range(3)) for i in range(steps+1)]
    return abs(angle)*radius,list(zip(points,points[1:]))

def curved_evidence(body):
    rounds=Counter(); visual=defaultdict(list); seen=set(); unresolved=0
    for face in body.faces:
        try:
            tor=adsk.core.Torus.cast(face.geometry)
            if not tor: continue
            origin=tuple(x*10 for x in xyz(tor.origin)); axis=unit3(xyz(tor.axis))
            R=tor.majorRadius*10; r=tor.minorRadius*10
            ends=[]
            for edge in face.edges:
                c=adsk.core.Circle3D.cast(edge.geometry) or adsk.core.Arc3D.cast(edge.geometry)
                if not c or abs(c.radius*10-r)>0.1: continue
                center=tuple(x*10 for x in xyz(c.center)); delta=tuple(center[i]-origin[i] for i in range(3))
                if abs(math.sqrt(dot(delta,delta))-R)>0.2 or abs(dot(delta,axis))>0.2: continue
                normal=unit3(xyz(c.normal))
                if abs(dot(normal,axis))>0.01 or abs(dot(normal,unit3(delta)))>0.01: continue
                if not any(distance(center,x)<0.1 for x in ends): ends.append(center)
            arc=bend_arc(origin,axis,R,r,ends,face.area*100)
            if not arc:
                unresolved+=1; continue
            length,segs=arc
            mid=segs[len(segs)//2][0]
            key=(tuple(round(x,2) for x in origin),round(R,2),round(r,2),tuple(sorted(tuple(round(x,2) for x in p) for p in ends)),tuple(round(x,1) for x in mid))
            if key in seen: continue
            seen.add(key)
            dia=round(r*2,2); rounds[(dia,round(length,2))]+=1; visual[dia].extend(segs)
        except Exception:
            unresolved+=1
    return rounds,visual,unresolved

def history_diagnostic(app):
    # Read-only metadata; never roll timeline or use past bodies for quantities.
    try:
        design=adsk.fusion.Design.cast(app.activeProduct)
        return 'Historial: %s operaciones; solo informativo. Geometria final visible manda.'%design.timeline.count
    except Exception:
        return 'Historial no disponible; solo geometria final visible.'

def anchored_runs(spans,tol,section):
    """Merge continuous supported intervals; never bridge an empty interval.
    Junction extensions require a clean geometric anchor in the same run.
    """
    runs=[]; run=[]
    def flush():
        if run and any(k==2 for _,_,k in run):
            # Keep short clean extensions connected to the rest of the member.
            # Long chains of junction-only intervals are not reliable endpoints.
            first=next(i for i,x in enumerate(run) if x[2]==2)
            last=max(i for i,x in enumerate(run) if x[2]==2)
            lo,hi=run[first][0],run[last][1]
            if lo-run[0][0]<=section*2+tol: lo=run[0][0]
            if run[-1][1]-hi<=section*2+tol: hi=run[-1][1]
            if hi-lo>=section*1.5: runs.append((lo,hi))
    for lo,hi,kind in spans:
        if not kind or (run and lo>run[-1][1]+tol):
            flush(); run=[]
        if kind: run.append((lo,hi,kind))
    flush()
    return runs

def extend_anchored_run(lo, hi, cuts, classify, section, tol=0.2):
    """Extend only a previously recognized member. Junction-only intervals
    are provisional until a clean section reappears beyond them. Stop at voids.
    All returned endpoints lie on real geometry boundaries, not a fixed allowance.
    """
    def walk(start, direction):
        boundaries=sorted((x for x in cuts if (x-start)*direction>tol/10),reverse=direction<0)
        last=start; confirmed=start; pending=0.0
        for end in boundaries:
            length=abs(end-last)
            if length<tol/10: continue
            kind=classify(min(last,end),max(last,end))
            if not kind: break
            if kind==2:
                confirmed=end; pending=0.0
            else:
                pending+=length
                if pending>2*section+tol: break
            last=end
        return confirmed
    return walk(lo,-1),walk(hi,1)

def perimeter_samples(a,b):
    # Exterior wall probes, independent of whether the core is filled.
    # Offset from the outer surface is a numerical tolerance, not wall thickness.
    e=min(0.08,a/30,b/30)
    return ([(sx*(a/2-e),y) for sx in (-1,1) for y in (-b/4,0,b/4)]
            +[(x,sy*(b/2-e)) for sy in (-1,1) for x in (-a/4,0,a/4)])

def section_candidates(records, catalog=(), visual=None, contains=None, details=None, discover=False):
    # Reconstruct constant sections from four supporting planes, then test
    # actual solid cross sections. Length is a lower bound at fused joints.
    tol=0.2
    def cross(a,b): return (a[1]*b[2]-a[2]*b[1],a[2]*b[0]-a[0]*b[2],a[0]*b[1]-a[1]*b[0])
    def span(pts,v):
        x=[dot(p,v) for p in pts]; return min(x),max(x)
    dims=set()
    for m in catalog:
        if not any(k in norm(m.get('family','')+' '+m.get('name','')) for k in ('perfileria','pletina')): continue
        sec=material_section(m)
        if sec and sec[0]=='rect':
            a,b=sec[1:]
            if min(a,b)>0: dims.update(((a,b),(b,a)))
    normals=defaultdict(list)
    # Equivalent oblique normals may differ by floating-point noise. Group by
    # angular tolerance and recompute each plane offset in the common frame.
    for n,d,p,axes,fid,area in records:
        rep=next((k for k in normals if dot(k,n)>1-1e-10),None)
        if rep is None: rep=n
        normals[rep].append((dot(p[0],rep),p))
    result=Counter(); found={}; orientations={}; budget=0; extension_budget=0
    # Candidate plane pairs at catalogue distances; new sections require
    # manual review until sufficient independent evidence is available.
    for n,faces in normals.items():
        for t,other in normals.items():
            if n>=t or abs(dot(n,t))>1e-5: continue
            axis=canonical(cross(n,t))
            def pairs(fs,size):
                coords=sorted(set(round(d,3) for d,_ in fs))
                return [(x,y) for i,x in enumerate(coords) for y in coords[i+1:] if abs(y-x-size)<=tol]
            local_dims=set(dims) if not discover else set()
            if discover:
                # Width of a supporting side is measured in the local cross-section frame.
                # Require repeated evidence on parallel sides before proposing a dimension.
                def widths(fs, transverse):
                    counts=defaultdict(set)
                    for d,p in fs:
                        lo,hi=span(p,transverse); axial=span(p,axis)
                        width=round(hi-lo,2)
                        if width>tol and axial[1]-axial[0]>=1.5*width:
                            counts[width].add(round(d,2))
                    return [w for w,planes in counts.items() if len(planes)>=2]
                local_dims={(a,b) for a in widths(other,n) for b in widths(faces,t)}
                # Limit complexity per orientation; never silently truncate.
                if len(local_dims)>100:
                    raise ValueError('Demasiadas secciones geometricas posibles en una orientacion')
            for a,b in sorted(local_dims):
                for u,v in pairs(faces,a):
                    for w,z in pairs(other,b):
                        sides=[]
                        for fs,target,trans,low,high in ((faces,u,t,w,z),(faces,v,t,w,z),(other,w,n,u,v),(other,z,n,u,v)):
                            intervals=[]
                            for d,p in fs:
                                if abs(d-target)>tol: continue
                                x,y=span(p,trans)
                                if min(y,high)-max(x,low)<min(high-low, (y-x))*0.5 or min(y,high)-max(x,low)<tol: continue
                                intervals.append(span(p,axis))
                            sides.append(intervals)
                        if not all(sides):
                            # Only relax for oblique members, with three independent
                            # supporting sides. Full cross-section probes still apply.
                            oblique=sorted(abs(x) for x in axis)[1]>1e-5
                            if (not discover and not oblique) or sum(bool(side) for side in sides)<3: continue
                        cuts=sorted(set(round(x,3) for side in sides for interval in side for x in interval))
                        center=tuple(n[k]*(u+v)/2+t[k]*(w+z)/2 for k in range(3))
                        def solid(t0,x,y): return contains(tuple(center[k]+axis[k]*t0+n[k]*x+t[k]*y for k in range(3)))
                        # Split at all geometric boundaries, then distinguish a clean
                        # section from a filled junction. A junction alone is never
                        # sufficient to invent a profile: it needs an anchored run.
                        spans=[]
                        eps=min(0.5,a/10,b/10)
                        inside=perimeter_samples(a,b)
                        outside=[(a/2+eps,0),(-a/2-eps,0),(0,b/2+eps),(0,-b/2-eps)]
                        for lo,hi in zip(cuts,cuts[1:]):
                            if hi-lo<tol: continue
                            mid=(lo+hi)/2
                            flags=[any(l-tol<=mid<=h+tol for l,h in side) for side in sides]
                            support=sum(flags)
                            if support<2 or contains is None:
                                spans.append((lo,hi,0)); continue
                            budget+=1
                            if budget>12000: raise ValueError('Analisis rectangular limitado: demasiadas combinaciones; aisla una parte del diseno.')
                            stations=(lo+(hi-lo)*.15,mid,hi-(hi-lo)*.15)
                            full=all(all(solid(station,x,y) for x,y in inside) for station in stations)
                            clean=full and all(not any(solid(station,x,y) for x,y in outside) for station in stations)
                            # At a welded intersection, exterior points can be inside
                            # the crossing member. Accept a bridge only if opposite
                            # supporting faces still establish its section.
                            opposite=(flags[0] and flags[1]) or (flags[2] and flags[3])
                            junction=full and (opposite or support>=3) and hi-lo<=2*max(a,b)+tol
                            spans.append((lo,hi,2 if clean else 1 if junction else 0))
                        accepted=anchored_runs(spans,tol,max(a,b))
                        if not accepted: continue
                        # Side faces alone can terminate at a weld. Include axial
                        # boundaries from end caps and other nearby faces as well.
                        endpoint_cuts=set(cuts)
                        for _,_,pts,_,_,_ in records:
                            nu,nv=span(pts,n); tw,tz=span(pts,t)
                            if nv<u-tol or nu>v+tol or tz<w-tol or tw>z+tol: continue
                            endpoint_cuts.update(round(dot(p,axis),3) for p in pts)
                        # Short sampling steps catch local obstructions at joints.
                        # Test more than the centre of each cross-section, and
                        # reject a smaller section inside a wider solid.
                        inner=inside
                        outer=[(sx*(a/2+eps),y) for sx in (-1,1) for y in (-b/4,0,b/4)]+[(x,sy*(b/2+eps)) for sy in (-1,1) for x in (-a/4,0,a/4)]
                        cache={}
                        def classify_endpoint(lo,hi):
                            nonlocal extension_budget
                            key0=(lo,hi)
                            if key0 in cache: return cache[key0]
                            count=max(1,int(math.ceil((hi-lo)/max(1.0,min(a,b)/2))))
                            # Never cross an untested region on a complex model.
                            if extension_budget+count>12000: return 0
                            extension_budget+=count
                            clean=True
                            for i in range(count):
                                station=lo+(hi-lo)*(i+0.5)/count
                                if not all(solid(station,x,y) for x,y in inner):
                                    cache[key0]=0; return 0
                                if any(solid(station,x,y) for x,y in outer): clean=False
                            cache[key0]=2 if clean else 1
                            return cache[key0]
                        sec=tuple(sorted((a,b),reverse=True)); key=(axis,tuple(round(x,2) for x in center),sec)
                        orientations[key]=(n,t,a,b)
                        for lo,hi in accepted:
                            lo,hi=extend_anchored_run(lo,hi,endpoint_cuts,classify_endpoint,max(a,b),tol)
                            if hi-lo>=max(a,b)*1.5: found.setdefault(key,[]).append((lo,hi))
    for (axis,center,(a,b)),intervals in found.items():
        merged=[]
        for lo,hi in sorted(intervals):
            if merged and lo<=merged[-1][1]+tol: merged[-1]=(merged[-1][0],max(hi,merged[-1][1]))
            else: merged.append((lo,hi))
        for lo,hi in merged:
            result[(a,b,round(hi-lo,2))]+=1
            seg=tuple(tuple(center[k]+axis[k]*q for k in range(3)) for q in (lo,hi))
            if visual is not None: visual.setdefault((a,b),[]).append(seg)
            if details is not None:
                n,t,w,h=orientations[(axis,center,(a,b))]
                details.append((a,b,seg,n,w,h))
    return result

def rectangular_candidates(body,catalog=(),visual=None,details=None,discover=False):
    records=[]
    for face in body.faces:
        try:
            plane=adsk.core.Plane.cast(face.geometry)
            if not plane: continue
            normal=canonical(xyz(plane.normal))
            points=[tuple(x*10 for x in xyz(v.geometry)) for v in face.vertices]
            if len(points)<3: continue
            axes=set()
            for edge in face.edges:
                if not adsk.core.Line3D.cast(edge.geometry): continue
                v=tuple(y-x for x,y in zip(xyz(edge.startVertex.geometry),xyz(edge.endVertex.geometry)))
                if dot(v,v)>1e-12: axes.add(tuple(round(x,8) for x in canonical(v)))
            records.append((normal,dot(points[0],normal),points,axes,str(face.tempId),face.area*100))
        except Exception: continue
    def contains(p):
        state=body.pointContainment(adsk.core.Point3D.create(*(x/10 for x in p)))
        return state in (adsk.fusion.PointContainment.PointInsidePointContainment, adsk.fusion.PointContainment.PointOnPointContainment)
    return section_candidates(records,catalog,visual,contains,details,discover)

def distance(a,b):
    return math.sqrt(sum((x-y)**2 for x,y in zip(a,b)))

def profile_registry(details):
    """One envelope for coincident/nested parallel candidates; keep separate crossings."""
    accepted=[]
    for d in sorted(details,key=lambda d:(d[0]*d[1],distance(*d[2])),reverse=True):
        a,b,(p,q),n,w,h=d
        axis=unit3(tuple(y-x for x,y in zip(p,q)))
        t=unit3(cross3(axis,n))
        duplicate=False
        for old in accepted:
            A,B,(P,Q),N,W,H=old
            ax=unit3(tuple(y-x for x,y in zip(P,Q)))
            if abs(dot(axis,ax))<0.99999: continue
            T=unit3(cross3(ax,N))
            # Compare envelopes in the older member's frame.
            if max(abs(dot(n,N)),abs(dot(n,T)))<0.99999: continue
            delta=tuple(x-y for x,y in zip(p,P))
            ww,hh=(w,h) if abs(dot(n,N))>0.99999 else (h,w)
            if abs(dot(delta,N))+ww/2>W/2+0.2 or abs(dot(delta,T))+hh/2>H/2+0.2: continue
            lo,hi=sorted((dot(delta,ax),dot(tuple(x-y for x,y in zip(q,P)),ax)))
            if lo>=-0.2 and hi<=distance(P,Q)+0.2:
                duplicate=True; break
        if not duplicate: accepted.append(d)
    return accepted

def rect_totals(details):
    counts=Counter(); visual=defaultdict(list)
    for a,b,seg,_,_,_ in details:
        counts[(a,b,round(distance(*seg),2))]+=1
        visual[(a,b)].append(seg)
    return counts,visual

def temporary_profile(manager, detail):
    a,b,seg,normal,width,height=detail
    p,q=seg; length=distance(p,q)
    center=adsk.core.Point3D.create(*((x+y)/20 for x,y in zip(p,q)))
    axis=adsk.core.Vector3D.create(*((y-x)/length for x,y in zip(p,q)))
    side=adsk.core.Vector3D.create(*normal)
    box=adsk.core.OrientedBoundingBox3D.create(center,axis,side,length/10,width/10,height/10)
    tool=manager.createBox(box)
    if not tool: raise ValueError('No se pudo construir prisma temporal')
    return tool

def subtract_profile(manager, residual, tool, require_full=False):
    """Never mutate document or the last valid residual on a failed operation.
    Return residual, volume removed in cm3, acceptance. None is empty residual.
    """
    if residual is None: return None,0,False
    before=residual.volume; work=manager.copy(residual)
    if not work or not work.isTemporary: raise ValueError('Copia temporal no disponible')
    if not manager.booleanOperation(work,tool,adsk.fusion.BooleanTypes.DifferenceBooleanType):
        # A completely covered body can produce an empty Boolean result.
        inter=manager.copy(residual)
        if inter and manager.booleanOperation(inter,tool,adsk.fusion.BooleanTypes.IntersectionBooleanType) and abs(inter.volume-before)<=max(0.001,before*0.0001):
            if require_full and before < tool.volume*0.995: return residual,0,False
            return None,before,True
        raise ValueError('Resta booleana temporal no completada')
    after=work.volume; removed=before-after
    if removed < -0.001: raise ValueError('Volumen residual incoherente')
    if require_full and (removed<=0 or removed < tool.volume*0.995): return residual,0,False
    return (None if after<=0.00001 else work),max(0,removed),True

def residual_recovery(body, catalog, details, round_visual, pending=None):
    """Second pass on the unassigned solid, not a length allowance.
    Only add prisms almost entirely contained in the remaining volume.
    """
    manager=adsk.fusion.TemporaryBRepManager.get()
    residual=manager.copy(body)
    if not residual or not residual.isTemporary: raise ValueError('Copia temporal no disponible')
    original=body.volume
    for dia,segs in round_visual.items():
        for p,q in segs:
            if residual is None: break
            tool=manager.createCylinderOrCone(adsk.core.Point3D.create(*(x/10 for x in p)),dia/20,adsk.core.Point3D.create(*(x/10 for x in q)),dia/20)
            if not tool: raise ValueError('Cilindro temporal no disponible')
            residual,_,_=subtract_profile(manager,residual,tool)
    for detail in details:
        if residual is None: break
        residual,_,_=subtract_profile(manager,residual,temporary_profile(manager,detail))
    before=residual.volume if residual is not None else 0
    recovered=[]
    for pass_no in range(3):
        if residual is None or residual.volume<=0.001: break
        extra=[]
        rectangular_candidates(residual,catalog,details=extra,discover=(pass_no==2))
        changed=False
        for detail in sorted(extra,key=lambda d:distance(*d[2])*d[0]*d[1],reverse=True):
            if residual is None: break
            try:
                tool=temporary_profile(manager,detail)
                volume=tool.volume
                new,removed,ok=subtract_profile(manager,residual,tool,False)
                if ok:
                    a,b=detail[:2]
                    wall=min(0.5,a/4,b/4)
                    min_fraction=1-(a-2*wall)*(b-2*wall)/(a*b)
                    ok=ok and removed>=volume*min_fraction*0.9 and removed>0.00001
                    # Reject a duplicate envelope even if a small residual sliver remains.
                    ok=ok and len(profile_registry(details+recovered+[detail]))>len(profile_registry(details+recovered))
            except Exception:
                continue
            if ok:
                residual=new; recovered.append(detail); changed=True
        if not changed and pass_no==2: break
    after=residual.volume if residual is not None else 0
    if pending is not None and residual is not None:
        for edge in residual.edges:
            try:
                ev=edge.evaluator
                ok,start,end=ev.getParameterExtents()
                if not ok: continue
                ok,points=ev.getStrokes(start,end,0.05)
                if ok:
                    pending.extend((tuple(v*10 for v in xyz(p)),tuple(v*10 for v in xyz(q))) for p,q in zip(points,points[1:]))
            except Exception:
                try:
                    if adsk.core.Line3D.cast(edge.geometry):
                        pending.append(tuple(tuple(v*10 for v in xyz(x.geometry)) for x in (edge.startVertex,edge.endVertex)))
                except Exception: pass
    return recovered,original,before,after

def material_name_key(name):
    return re.sub(r'\s+', '', norm(name).replace('×','x').replace(',','.'))


def resolve_manual_material(name, cat):
    name=name.strip()
    if not name or any(c in name for c in '=\n\r'):
        raise ValueError('Indica una denominacion valida.')
    matches=[m for m in cat if catalog_name(m['name'])==catalog_name(name) or material_name_key(m['name'])==material_name_key(name)]
    if matches:
        if len(matches)==1 and linear_material_kind(matches[0]): return matches[0]
        raise ValueError('La denominacion ya existe en Stock. Selecciona la ficha correcta en el desplegable.')
    return {'id':'','name':name,'family':'','unit':'mm','pending_stock':True}


def concept_payload(name, rows, prefabricated=(), cut_rows=()):
    totals=defaultdict(Decimal); ids={}; labels={}; pending={}
    for m,mm,qty in rows:
        if not m.get('pending_stock') and not linear_material_kind(m): raise ValueError('Material no lineal o sin familia/unidad compatible.')
        mid=m.get('id',''); label=m['name']; val=Decimal(str(mm))*Decimal(str(qty))
        if not val.is_finite() or val<=0 or not label or any(x in label for x in '=\n\r') or (not mid and not m.get('pending_stock')): raise ValueError('Material o longitud no valida.')
        key=material_name_key(label)
        if key in labels and (labels[key]!=label or ids.get(labels[key],'')!=mid): raise ValueError('Dos fichas tienen el mismo nombre: selecciona una sola ficha por material.')
        labels[key]=label
        if mid: ids[label]=mid
        else: pending[label]=True
        totals[label]+=val
    unit_totals=Counter()
    unit_ids={}
    unit_labels={}
    for material,quantity in prefabricated:
        label=material['name']
        mid=material.get('id','')
        if not is_prefabricated_stock(material) or not mid or not label or any(x in label for x in '=\n\r') or not isinstance(quantity,int) or quantity<1:
            raise ValueError('Selecciona una ficha de prefabricado por unidades.')
        key=material_name_key(label)
        if key in unit_labels and (unit_labels[key]!=label or unit_ids[label]!=mid):
            raise ValueError('Dos fichas de prefabricado tienen el mismo nombre: selecciona una sola ficha por material.')
        unit_labels[key]=label
        unit_ids[label]=mid
        unit_totals[label]+=quantity
    if not name.strip() or not (totals or unit_totals): raise ValueError('Indica el nombre y al menos un material.')
    concept={'name':name.strip(),'vars':['cantidad'],'lines':[label+'='+format(v,'f')+'*cantidad' for label,v in totals.items()],'units':[label+'='+str(qty)+'*cantidad' for label,qty in unit_totals.items()],'stockLinks':{'lines':ids,'units':unit_ids}}
    # Only export a complete, sum-verified recipe for each material. Never
    # manufacture individual lengths from a manually edited aggregate.
    grouped_cuts=defaultdict(Counter)
    for material,length,quantity in cut_rows:
        length=Decimal(str(length)); quantity=Decimal(str(quantity))
        if not length.is_finite() or length<=0 or not quantity.is_finite() or quantity<=0 or quantity!=quantity.to_integral_value():
            raise ValueError('Longitud o cantidad de corte no valida.')
        grouped_cuts[material['name']][length]+=int(quantity)
    cuts={}
    for label,entries in grouped_cuts.items():
        if label in totals and abs(sum((l*q for l,q in entries.items()),Decimal(0))-totals[label])<=Decimal('0.005'):
            cuts[label]=[{'mm':float(l),'qty':q} for l,q in sorted(entries.items(),reverse=True)]
    if totals:
        concept['fusionCutsRequiredV1']=True
        concept['cutsV1']=cuts
        concept['commercialBarMmV1']=6000
    if pending: concept['ldhPendingStockMaterials']=list(pending)
    return {'format':'ldh_concepts_v2','concepts':[concept],'variableConceptsV1':[]}


def sub3(a,b): return tuple(x-y for x,y in zip(a,b))

def covered_point(p, rects, rounds, tolerance=0.35):
    """Membership in recognised exterior envelopes, in millimetres."""
    for a,b,(start,end),normal,w,h in rects:
        length=distance(start,end)
        if length<=0: continue
        axis=unit3(sub3(end,start)); side=unit3(cross3(axis,normal)); delta=sub3(p,start)
        if -tolerance<=dot(delta,axis)<=length+tolerance and abs(dot(delta,normal))<=w/2+tolerance and abs(dot(delta,side))<=h/2+tolerance:
            return True
    for dia,segs in rounds.items():
        for start,end in segs:
            delta=sub3(end,start); length2=dot(delta,delta)
            if length2<=0: continue
            t=max(0,min(1,dot(sub3(p,start),delta)/length2))
            nearest=tuple(start[i]+t*delta[i] for i in range(3))
            if distance(p,nearest)<=dia/2+tolerance: return True
    return False

def uncovered_segments(segments,rects,rounds):
    out=[]
    for p,q in segments:
        count=max(1,int(math.ceil(distance(p,q)/2)))
        def at(t): return tuple(p[i]+t*(q[i]-p[i]) for i in range(3))
        run=None
        for i in range(count):
            free=not covered_point(at((i+.5)/count),rects,rounds)
            if free and run is None: run=i
            if not free and run is not None:
                out.append((at(run/count),at(i/count))); run=None
        if run is not None: out.append((at(run/count),q))
    return out

def plate_candidates(body, rects, rounds):
    """Paired broad exterior planar faces; square plates are allowed.
    Conservative: incomplete or obscured faces remain for review.
    """
    planes=[]
    for face in body.faces:
        try:
            plane=adsk.core.Plane.cast(face.geometry)
            if not plane: continue
            n=canonical(xyz(plane.normal)); pts=[tuple(x*10 for x in xyz(v.geometry)) for v in face.vertices]
            if len(pts)<4: continue
            axes=[]
            for edge in face.edges:
                if not adsk.core.Line3D.cast(edge.geometry): continue
                a,b=(tuple(x*10 for x in xyz(v.geometry)) for v in (edge.startVertex,edge.endVertex))
                if distance(a,b)>0.2: axes.append((distance(a,b),canonical(sub3(b,a))))
            if not axes: continue
            u=max(axes,key=lambda x:x[0])[1]; v=unit3(cross3(n,u))
            lo,hi=min(dot(p,u) for p in pts),max(dot(p,u) for p in pts)
            bot,top=min(dot(p,v) for p in pts),max(dot(p,v) for p in pts)
            L,W=hi-lo,top-bot
            if min(L,W)<=0.2 or face.area*100<0.7*L*W: continue
            planes.append((n,dot(pts[0],n),u,v,lo,hi,bot,top,pts))
        except Exception: continue
    found=[]
    for i,(n,d,u,v,lo,hi,bot,top,pts) in enumerate(planes):
        L,W=hi-lo,top-bot
        for N,D,U,V,_,_,_,_,other in planes[i+1:]:
            thickness=abs(D-d)
            if abs(dot(n,N))<.99999 or thickness<.2 or thickness>min(L,W)/3: continue
            bounds=(min(dot(p,u) for p in other),max(dot(p,u) for p in other),min(dot(p,v) for p in other),max(dot(p,v) for p in other))
            if any(abs(a-b)>.35 for a,b in zip(bounds,(lo,hi,bot,top))): continue
            def point(x,y,z): return tuple(u[k]*x+v[k]*y+n[k]*z for k in range(3))
            center=(d+D)/2
            probes=[point(lo+L*f,bot+W*g,center) for f in (.15,.5,.85) for g in (.15,.5,.85)]
            if any(covered_point(p,rects+found,rounds) for p in probes): continue
            try:
                states=[body.pointContainment(adsk.core.Point3D.create(*(x/10 for x in p))) for p in probes]
                if sum(x==adsk.fusion.PointContainment.PointInsidePointContainment for x in states)<7: continue
            except Exception: continue
            if L>=W:
                seg=(point(lo,(bot+top)/2,center),point(hi,(bot+top)/2,center)); width=W; normal=v
            else:
                seg=(point((lo+hi)/2,bot,center),point((lo+hi)/2,top,center)); width=L; normal=u
            found.append((round(width,2),round(thickness,2),seg,normal,width,thickness))
    return found

def plate_face_records(body):
    """Planar exterior evidence, in mm. Keep actual face area (holes excluded)."""
    records=[]
    for face in body.faces:
        try:
            plane=adsk.core.Plane.cast(face.geometry)
            if not plane: continue
            n=canonical(xyz(plane.normal))
            pts=[tuple(x*10 for x in xyz(v.geometry)) for v in face.vertices]
            axes=[]
            for edge in face.edges:
                if not adsk.core.Line3D.cast(edge.geometry): continue
                if not edge.startVertex or not edge.endVertex: continue
                a,b=(tuple(x*10 for x in xyz(v.geometry)) for v in (edge.startVertex,edge.endVertex))
                if distance(a,b)>.2: axes.append((distance(a,b),canonical(sub3(b,a))))
            if len(pts)>=3 and axes:
                records.append((n,dot(pts[0],n),pts,axes,face.area*100))
        except Exception: continue
    return records


def supplemental_plates(records, contains, rects, rounds):
    """Recover *candidate* flat stock with holes or trimmed faces.
    No catalogue dimensions are used. Require opposite broad faces,
    actual thickness side evidence and samples of surviving solid. A face
    already attributed to a profile cannot generate another plate.
    Bounding blank lengths are estimates, not certified cut lengths.
    """
    found=[]
    notices=[]
    tol=.35
    def span(pts,axis):
        vals=[dot(p,axis) for p in pts]; return min(vals),max(vals)
    def overlap(a,b): return max(0,min(a[1],b[1])-max(a[0],b[0]))
    for i,(n,d,pts,axes,area) in enumerate(records):
        u=max(axes,key=lambda x:x[0])[1]
        v=unit3(cross3(n,u))
        if abs(dot(n,u))>1e-5: continue
        x=span(pts,u); y=span(pts,v); L=x[1]-x[0]; W=y[1]-y[0]
        if min(L,W)<=.8 or area<.30*L*W: continue
        for N,D,other,_,other_area in records[i+1:]:
            if dot(n,N)<.99999: continue
            t=abs(D-d)
            if t<.2 or t>min(L,W)/3: continue
            xx=span(other,u); yy=span(other,v)
            # Both broad faces need common material and a similar footprint.
            if overlap(x,xx)<.65*max(L,xx[1]-xx[0]) or overlap(y,yy)<.65*max(W,yy[1]-yy[0]): continue
            lo,hi=min(x[0],xx[0]),max(x[1],xx[1]); bot,top=min(y[0],yy[0]),max(y[1],yy[1]); A,B=hi-lo,top-bot
            if min(area,other_area)<.30*A*B: continue
            # A broad face extending far beyond its mate may belong to a frame.
            if max(area,other_area)>3*min(area,other_area): continue
            zlo,zhi=sorted((d,D)); z=(d+D)/2
            def point(a,b,c): return tuple(u[k]*a+v[k]*b+n[k]*c for k in range(3))
            # Side faces must span the actual thickness and bound the blank.
            sides=set()
            for sn,sd,sp,_,sa in records:
                for axis,trans,limits,across,tag in ((u,v,(lo,hi),(bot,top),'u'),(v,u,(bot,top),(lo,hi),'v')):
                    if abs(dot(sn,axis))<.99999: continue
                    s0,s1=span(sp,n)
                    if abs(s0-zlo)>tol or abs(s1-zhi)>tol: continue
                    q0,q1=span(sp,trans)
                    if overlap((q0,q1),across)<min(5.,(across[1]-across[0])*.25): continue
                    pos=dot(sp[0],axis)
                    for j,limit in enumerate(limits):
                        if abs(pos-limit)<=tol: sides.add((tag,j))
            # An opposite pair plus one side in the other direction. Otherwise
            # irregular contour is left for review rather than invented stock.
            if len(sides)<3: continue
            samples=[point(lo+A*f,bot+B*g,z) for f in (.08,.22,.36,.5,.64,.78,.92) for g in (.08,.22,.36,.5,.64,.78,.92)]
            try: solid=[p for p in samples if contains(p)]
            except Exception: continue
            if len(solid)<.35*len(samples): continue
            covered=sum(covered_point(p,rects+found,rounds) for p in solid)
            if covered>max(1,.15*len(solid)): continue
            # Verify the solid is thin, not just a slab sampled within a larger
            # member. Allow a minority of welded contacts on either face.
            delta=max(.25,min(1.,t/4))
            outside=[]
            for f in (.15,.35,.65,.85):
                for g in (.15,.35,.65,.85):
                    for zz in (zlo-delta,zhi+delta): outside.append(point(lo+A*f,bot+B*g,zz))
            try:
                if sum(contains(p) for p in outside)>len(outside)*.25: continue
            except Exception: continue
            if A>=B:
                seg=(point(lo,(bot+top)/2,z),point(hi,(bot+top)/2,z)); width=B; normal=v
            else:
                seg=(point((lo+hi)/2,bot,z),point((lo+hi)/2,top,z)); width=A; normal=u
            candidate=(round(width,2),round(t,2),seg,normal,width,t)
            # Preserve established profiles and pletinas; never replace one
            # with a newly inferred broad envelope.
            if any(covered_point(p,rects+found,rounds) for p in (seg[0],seg[1])): continue
            found.append(candidate)
            notices.append('Pieza plana candidata %.2f x %.2f x %.2f mm (envolvente; verificar pletina o chapa)'%(max(A,B),min(A,B),t))
    return found,notices


def add_supplemental_plates(body, rects, rounds):
    def contains(p):
        state=body.pointContainment(adsk.core.Point3D.create(*(x/10 for x in p)))
        return state==adsk.fusion.PointContainment.PointInsidePointContainment
    return supplemental_plates(plate_face_records(body),contains,rects,rounds)


def joined_plate_candidates(records, contains, rects, rounds):
    """Flat blank attached to another member: one full face, four side walls,
    and partial coplanar opposite faces. Dimensions are measured, not catalogued.
    Interior samples exclude voids and already attributed material.
    """
    found=[]; notices=[]; tol=.35
    def span(pts,axis):
        vals=[dot(p,axis) for p in pts]; return min(vals),max(vals)
    def ov(a,b): return max(0.,min(a[1],b[1])-max(a[0],b[0]))
    for n,d,pts,axes,area in records:
        u=max(axes,key=lambda x:x[0])[1]; v=unit3(cross3(n,u))
        if abs(dot(n,u))>1e-5: continue
        x=span(pts,u); y=span(pts,v); A=x[1]-x[0]; B=y[1]-y[0]
        if min(A,B)<.8 or area<.60*A*B: continue
        # Derive thickness only from actual side faces adjacent to the broad face.
        sides=defaultdict(set)
        for sn,sd,sp,_,sa in records:
            if abs(dot(sn,n))>1e-5: continue
            zz=span(sp,n)
            if abs(zz[0]-d)<=tol: D=zz[1]
            elif abs(zz[1]-d)<=tol: D=zz[0]
            else: continue
            t=abs(D-d)
            if t<.2 or t>min(A,B)/3: continue
            for ax,tr,limits,across,tag in ((u,v,x,y,'u'),(v,u,y,x,'v')):
                if abs(dot(sn,ax))<.99999: continue
                if ov(span(sp,tr),across)<.70*(across[1]-across[0]): continue
                pos=dot(sp[0],ax)
                for j,limit in enumerate(limits):
                    if abs(pos-limit)<=tol: sides[round(D,3)].add((tag,j))
        for D,evidence in sides.items():
            if len(evidence)<4: continue
            t=abs(D-d); z=(D+d)/2
            # The other broad face may be divided by the welded member. Sum
            # only fragments lying in the proposed footprint, not unrelated faces.
            opposite=0.
            for N,DD,pp,_,aa in records:
                if dot(N,n)<.99999 or abs(dot(pp[0],n)-D)>tol: continue
                xx=span(pp,u); yy=span(pp,v)
                if xx[0]<x[0]-tol or xx[1]>x[1]+tol or yy[0]<y[0]-tol or yy[1]>y[1]+tol: continue
                opposite+=min(aa,ov(xx,x)*ov(yy,y))
            if opposite<.18*A*B: continue
            def point(a,b,c): return tuple(u[k]*a+v[k]*b+n[k]*c for k in range(3))
            grid=(.08,.22,.36,.5,.64,.78,.92)
            samples=[point(x[0]+A*f,y[0]+B*g,z) for f in grid for g in grid]
            solid=[p for p in samples if contains(p)]
            if len(solid)<.50*len(samples): continue
            # Disallow a new plate occupying material already recognised.
            if sum(covered_point(p,rects+found,rounds) for p in solid)>.12*len(solid): continue
            delta=max(.25,min(1.,t/4))
            # The exposed side must really be exterior; the opposite side may
            # contact another member. Do not penalise that welded contact.
            exterior=d+math.copysign(delta,d-D)
            probes=[point(x[0]+A*f,y[0]+B*g,exterior) for f in grid for g in grid]
            if sum(contains(p) for p in probes)>.10*len(probes): continue
            if A>=B:
                seg=(point(x[0],sum(y)/2,z),point(x[1],sum(y)/2,z)); width=B; normal=v
            else:
                seg=(point(sum(x)/2,y[0],z),point(sum(x)/2,y[1],z)); width=A; normal=u
            candidate=(round(width,2),round(t,2),seg,normal,width,t)
            if any(covered_point(p,rects+found,rounds) for p in (seg[0],seg[1])): continue
            found.append(candidate)
            notices.append('Pieza plana unida candidata %.2f x %.2f x %.2f mm (cara opuesta fragmentada)'%(max(A,B),min(A,B),t))
    return found,notices


def blank_length_candidates(records, details, contains):
    """Use max longitudinal projection for an isolated member or a continuous
    complete exterior side on a combined member. Never infer from body bbox
    alone for combined members. Keep candidate evidence for review.
    """
    out=[]; changes=[]; tol=.22
    all_pts=[p for _,_,pts,_,_ in records for p in pts]
    for i,detail in enumerate(details):
        a,b,(P,Q),n,w,h=detail; L=distance(P,Q)
        if L<=0 or not all_pts:
            out.append(detail); continue
        ax=unit3(sub3(Q,P)); n=unit3(n); side=unit3(cross3(ax,n))
        def coords(p):
            d=sub3(p,P); return (dot(d,ax),dot(d,n),dot(d,side))
        xyzs=[coords(p) for p in all_pts]
        isolated=(len(details)==1 and all(abs(y)<=w/2+tol and abs(z)<=h/2+tol for _,y,z in xyzs))
        lo,hi=0.,L; mode=''
        if isolated:
            # All the actual planar vertices fit in the recognized cross-section.
            # A skew cap may leave a triangular wedge beyond the full section.
            mn,mx=min(c[0] for c in xyzs),max(c[0] for c in xyzs)
            if mn>=-3*max(a,b)-tol and mx<=L+3*max(a,b)+tol:
                lo,hi=min(0.,mn),max(L,mx); mode='envolvente de perfil independiente'
        else:
            # For joined bodies, a longitudinal face spanning the ENTIRE
            # transverse side and most of the recognized length can establish
            # a missing endpoint. Probe surviving perimeter along extension.
            support=[]
            for fn,fd,pts,_,area in records:
                if abs(dot(fn,ax))>1e-5: continue
                vals=[coords(p) for p in pts]; xs,ys,zs=zip(*vals)
                l,r=min(xs),max(xs)
                if r-l<=tol or min(r,L)-max(l,0.)<.70*L: continue
                is_n=abs(dot(fn,n))>.99999
                is_s=abs(dot(fn,side))>.99999
                if is_n:
                    good=abs(abs(sum(ys)/len(ys))-w/2)<=tol and min(zs)>=-h/2-tol and max(zs)<=h/2+tol and max(zs)-min(zs)>=h-2*tol; W=h
                elif is_s:
                    good=abs(abs(sum(zs)/len(zs))-h/2)<=tol and min(ys)>=-w/2-tol and max(ys)<=w/2+tol and max(ys)-min(ys)>=w-2*tol; W=w
                else: continue
                if good and area>=.78*(r-l)*W: support.append((l,r))
            def verified(start,end):
                if end-start<=tol or end-start>3*max(a,b)+tol: return False
                probes=perimeter_samples(w,h)
                count=max(2,int(math.ceil((end-start)/max(1.,min(w,h)/2))))
                for j in range(count):
                    x=start+(end-start)*(j+.5)/count
                    pp=[tuple(P[k]+ax[k]*x+n[k]*y+side[k]*z for k in range(3)) for y,z in probes]
                    if sum(contains(p) for p in pp)<.83*len(pp): return False
                return True
            for l,r in support:
                if l<lo-tol and verified(l,0.): lo=l
                if r>hi+tol and verified(L,r): hi=r
            mode='envolvente candidata en union'
        if hi-lo-L<=tol:
            out.append(detail); continue
        seg=tuple(tuple(P[k]+ax[k]*t for k in range(3)) for t in (lo,hi))
        candidate=(a,b,seg,detail[3],w,h)
        # Do not extend into a second recognized collinear member.
        other=details[:i]+details[i+1:]
        conflict=False
        for A,B,(U,V),N,W,H in other:
            oax=unit3(sub3(V,U))
            if abs(dot(ax,oax))<.99999: continue
            x1,y1,z1=coords(U); x2,y2,z2=coords(V)
            if abs(y1)>tol or abs(z1)>tol: continue
            ol,oh=sorted((x1,x2))
            if max(0,min(hi,oh)-max(lo,ol))>max(0,min(L,oh)-max(0,ol))+tol: conflict=True; break
        if conflict:
            out.append(detail); continue
        out.append(candidate)
        changes.append({'before_mm':round(L,2),'after_mm':round(hi-lo,2),'mode':mode,'before_segment_mm':detail[2],'after_segment_mm':seg,'section_mm':[a,b]})
    return out,changes


def residual_final(body, details, straight_rounds, return_residual=False):
    """Final actual BRep subtraction for the rectilinear envelope only.
    Curved profiles are not subtracted; their coverage is reported separately.
    """
    manager=adsk.fusion.TemporaryBRepManager.get()
    residual=manager.copy(body)
    if not residual or not residual.isTemporary: raise ValueError('Copia temporal no disponible')
    for dia,segs in straight_rounds.items():
        for p,q in segs:
            if residual is None: break
            tool=manager.createCylinderOrCone(adsk.core.Point3D.create(*(x/10 for x in p)),dia/20,adsk.core.Point3D.create(*(x/10 for x in q)),dia/20)
            if not tool: raise ValueError('Cilindro temporal no disponible')
            residual,_,_=subtract_profile(manager,residual,tool)
    for detail in details:
        if residual is None: break
        residual,_,_=subtract_profile(manager,residual,temporary_profile(manager,detail))
    pending=[]
    if residual is not None:
        for edge in residual.edges:
            try:
                ev=edge.evaluator; ok,start,end=ev.getParameterExtents()
                if ok:
                    ok,pts=ev.getStrokes(start,end,.05)
                    if ok: pending.extend((tuple(v*10 for v in xyz(p)),tuple(v*10 for v in xyz(q))) for p,q in zip(pts,pts[1:]))
            except Exception: pass
    volume=residual.volume if residual is not None else 0.
    return (volume,pending,residual) if return_residual else (volume,pending)



def row_breakdown(records):
    counts=Counter()
    for name,kind,length,qty in records:
        counts[(name,kind,round(float(length),2))]+=int(qty)
    return sorted(counts.items(),key=lambda item:(item[0][0],item[0][1],-item[0][2]))


def profile_color(i):
    colors=[('Naranja',(239,128,20,255)),('Azul',(40,140,255,255)),('Verde',(35,180,90,255)),('Violeta',(170,80,230,255)),('Turquesa',(20,190,190,255)),('Amarillo',(220,175,25,255)),('Rosa',(232,100,172,255)),('Indigo',(90,95,215,255))]
    if i<len(colors): return colors[i]
    h=.08+.77*(((i-len(colors)+1)*.61803398875)%1)
    r,g,b=colorsys.hsv_to_rgb(h,.70,.90)
    rgb=(int(r*255),int(g*255),int(b*255),255)
    return ('#%02X%02X%02X'%rgb[:3],rgb)

def short_solid_flat(a,b,length,segment=None,normal=None,w=None,h=None,contains=None):
    """A short, thin, solid blank is a flat-stock candidate, not a proof of supply.
    For a simple body the six-face/volume test has already proved solidity.
    For combined bodies verify the core independently of the external section.
    """
    if b<=.2 or b>a/3 or length>3*a or length<a*.8: return False
    if contains is None: return segment is None
    p,q=segment; ax=unit3(sub3(q,p)); n=unit3(normal); t=unit3(cross3(ax,n))
    return all(contains(tuple(p[k]+(q[k]-p[k])*f+n[k]*w*y+t[k]*h*z for k in range(3)))
               for f in (.2,.5,.8) for y in (-.25,0,.25) for z in (-.25,0,.25))


def nominal_review_section(catalog, shape, a, b, kind):
    """Normalize only to a unique compatible commercial section, not geometry.
    Distinct nearby catalogue sizes remain separate for manual review.
    """
    if shape == 'rect':
        a,b=sorted((a,b),reverse=True)
    candidates=set()
    for material in catalog:
        if linear_material_kind(material)!=kind: continue
        sec=material_section(material)
        if not sec or sec[0]!=shape: continue
        if abs(sec[1]-a)<=0.200000001 and abs(sec[2]-b)<=0.200000001:
            candidates.add(tuple(sec[1:]))
    if len(candidates)==1:
        return next(iter(candidates))
    return a,b


def consolidate_review(grouped,visual,breakdown,catalog=()):
    """Group thin rectangular sections by geometry, not by short-blank evidence.
    Commercial assignment remains editable per row or per selected segment.
    Preserve separate families for other sections and retain all evidence.
    """
    groups=defaultdict(float); drawings=defaultdict(list); details=defaultdict(list); flags={}
    for key,total in grouped.items():
        shape,a,b,uncertain=key
        records=breakdown.get(key,[])
        # New recognition populates per-family keys explicitly below; old keys
        # remain supported for diagnostics/replay. Thin ambiguous sections
        # are consolidated below without discarding the original evidence.
        kind=shape.split(':',1)[1] if ':' in shape else ('flat' if records and all(r[1].startswith(('Pletina','Pieza plana')) for r in records) else 'profile')
        base_shape=shape.split(':',1)[0]
        if base_shape=='rect' and 0<b<=10.01 and a>b:
            kind='flat'  # preference only; never inferred as a confirmed material
        # Normalize the review key only; keep measured lengths, segments and
        # original manufacturing descriptors unchanged.
        a,b=nominal_review_section(catalog,base_shape,a,b,kind)
        k=(base_shape,a,b,kind)
        groups[k]+=total; drawings[k].extend(visual.get(key,[])); details[k].extend(records)
        flags[k]=flags.get(k,False) or uncertain
    return groups,drawings,details,flags


def triangular_prism_evidence(records,volume):
    """Congruent triangular caps + volume of their extrusion, independent of name."""
    for i,(n,d,pts,axes,area) in enumerate(records):
        if len(pts)!=3 or area<=.1: continue
        for N,D,other,_,other_area in records[i+1:]:
            if len(other)!=3 or abs(dot(n,N))<.99999 or abs(area-other_area)>max(.1,area*.002): continue
            D=dot(other[0],n); height=abs(D-d)
            if height<=.2 or abs(area*height-volume)>max(.5,volume*.005): continue
            shift=tuple(x*(D-d) for x in n)
            if not all(min(distance(tuple(p[k]+shift[k] for k in range(3)),q) for q in other)<.05 for p in pts): continue
            sides=sorted(round(distance(pts[j],pts[(j+1)%3]),2) for j in range(3))
            return {'kind':'Prisma triangular','triangle_sides_mm':sides,'extrusion_mm':round(height,2),'triangle_area_mm2':round(area,2)}
    return None


def unresolved_piece(body,entry):
    try:
        box=body.orientedMinimumBoundingBox
        dims=sorted([box.length*10,box.width*10,box.height*10],reverse=True)
        volume=body.volume*1000
        proof=triangular_prism_evidence(plate_face_records(body),volume) if body.isSolid and not body.isSheetMetal else None
        return dict(proof or {'kind':'Chapa modelada' if body.isSheetMetal else 'Pieza especial sin clasificar'},body=entry['body'],box_mm=[round(x,2) for x in dims],volume_mm3=round(volume,2),material_status='pendiente de determinar',linear_mm=None)
    except Exception:
        return {'body':entry['body'],'kind':'Pieza sin clasificar','material_status':'pendiente de determinar','linear_mm':None}


def solid_face_pair_recovery(records,details,contains,rounds,protected=(),validate=None):
    """Recover only solid prismatic members proved by continuous opposite faces.
    Allows oblique end caps and gaps in previous detection, not gaps in material.
    A separate Boolean subtraction validates the result in Fusion. V20 remains
    the baseline if evidence, budget, or the Boolean check fails.
    """
    tol=.35; candidates=[]; budget=0; proposals=[]; accepted=list(details)
    if len(records)>220: raise ValueError('Demasiadas caras para pasada de continuidad; conservar candidatos previos.')
    def span(pts,v):
        p=[dot(x,v) for x in pts]; return min(p),max(p)
    def overlap(x,y): return max(0.,min(x[1],y[1])-max(x[0],y[0]))
    for i,(n,d,pts,axes,area) in enumerate(records):
        n=unit3(n); d=dot(pts[0],n)
        for N,D,pp,ax2,aa in records[i+1:]:
            if abs(dot(n,N))<.999999: continue
            D=dot(pp[0],n); w=abs(D-d)
            if w<=.8: continue
            # Axes come from real straight edges, not global bounding boxes.
            directions=[]
            for length,ax in sorted(axes+ax2,key=lambda x:x[0],reverse=True):
                ax=canonical(ax)
                if abs(dot(ax,n))>1e-5 or any(abs(dot(ax,old))>.999999 for old in directions): continue
                if length<1.5*w: continue
                directions.append(ax)
            for ax in directions:
                side=unit3(cross3(ax,n)); x=span(pts,ax); X=span(pp,ax); y=span(pts,side); Y=span(pp,side)
                h=y[1]-y[0]; L=x[1]-x[0]; LL=X[1]-X[0]
                if h<=.8 or max(abs(y[j]-Y[j]) for j in (0,1))>tol: continue
                lo,hi=min(x[0],X[0]),max(x[1],X[1]); cl,ch=max(x[0],X[0]),min(x[1],X[1]); length=hi-lo
                if ch-cl<1.5*max(w,h) or ch-cl<.70*max(L,LL): continue
                if area<.75*L*h or aa<.75*LL*h: continue
                center=tuple(n[k]*(d+D)/2+side[k]*sum(y)/2 for k in range(3))
                def point(t): return tuple(center[k]+ax[k]*t for k in range(3))
                seg=(point(lo),point(hi)); a,b=sorted((round(w,2),round(h,2)),reverse=True)
                detail=(a,b,seg,n,w,h)
                candidates.append((length*w*h,detail,cl-lo,ch-lo))
                if len(candidates)>2200: raise ValueError('Limite de candidatos de continuidad; conservar candidatos previos.')
    for _,cand,cl,ch in sorted(candidates,key=lambda x:x[0],reverse=True):
        a,b,(p,q),n,w,h=cand; L=distance(p,q); ax=unit3(sub3(q,p)); t=unit3(cross3(ax,n))
        anchors=[]; conflict=False
        for old in accepted:
            A,B,(P,Q),N,W,H=old
            if abs(A-a)>tol or abs(B-b)>tol: continue
            u=unit3(sub3(Q,P)); T=unit3(cross3(u,N))
            if abs(dot(ax,u))<.999999 or max(abs(dot(n,N)),abs(dot(n,T)))<.999999: continue
            delta=sub3(P,p)
            if abs(dot(delta,n))>tol or abs(dot(delta,t))>tol: continue
            lo,hi=sorted((dot(delta,ax),dot(sub3(Q,p),ax)))
            if min(hi,L)-max(lo,0)<=tol: continue
            if lo<-tol or hi>L+tol or old in protected: conflict=True; break
            anchors.append(old)
        if conflict: continue
        # When recovering a new member between existing transverse profiles,
        # do not count their welded ends as extra bar. Trim only tails that
        # are fully covered by already assigned envelopes and have no common
        # face support. Keep the actual overlapping side interval unchanged.
        if not anchors:
            def covered_tail(lo,hi):
                if hi-lo<=tol: return True
                count=max(2,int(math.ceil((hi-lo)/max(2.,min(w,h)/4))))
                if count>900: return False
                return all(covered_point(tuple(p[k]+ax[k]*(lo+(hi-lo)*(j+.5)/count)+n[k]*w*y+t[k]*h*z for k in range(3)),accepted,rounds)
                           for j in range(count) for y in (-.4,0,.4) for z in (-.4,0,.4))
            lo=cl if covered_tail(0,cl) else 0.
            hi=ch if covered_tail(ch,L) else L
            if lo>tol or hi<L-tol:
                P=tuple(p[k]+ax[k]*lo for k in range(3)); Q=tuple(p[k]+ax[k]*hi for k in range(3))
                p,q=P,Q; L=hi-lo; cl-=lo; ch-=lo; cand=(a,b,(p,q),n,w,h)
        oldlength=sum(distance(*d[2]) for d in anchors)
        if anchors and L<=oldlength+max(.5,L*.001): continue
        # An oblique cap can have a triangular cross section before the full
        # section begins. If exactly one continuous anchor exists and only
        # a short end extension is proposed, check the interior away from
        # the end tips; the tips still require positive new solid evidence.
        cap_only=False
        if len(anchors)==1:
            P,Q=anchors[0][2]
            amin,amax=sorted((dot(sub3(P,p),ax),dot(sub3(Q,p),ax)))
            cap_only=amin>=-tol and amax<=L+tol and max(amin,L-amax)<=max(w,h)+tol and L>3*max(w,h)
        if cap_only:
            cl=max(cl,min(amin+max(w,h),L/3))
            ch=min(ch,max(amax-max(w,h),L*2/3))
        others=[d for d in accepted if d not in anchors]
        # Probe the entire candidate in millimetres. All common stations must
        # contain the solid cross section; only the observed mitred caps may taper.
        count=max(5,int(math.ceil(L/max(2.,min(w,h)/4))))
        if count>900: continue
        budget+=count*14
        if budget>220000: raise ValueError('Limite de comprobaciones de continuidad; conservar candidatos previos.')
        novel=novel_solid=solid=0; samples=0; clean=0; failed=False; weak=0; common=0; weak_run=0
        def at(x,y,z): return tuple(p[k]+ax[k]*x+n[k]*y+t[k]*z for k in range(3))
        # Avoid accepting mostly coincident new members, or inventing a prism in a wide slab.
        for j in range(count):
            x=L*(j+.5)/count; hits=0; fresh=0
            for y in (-.4,0,.4):
                for z in (-.4,0,.4):
                    pt=at(x,w*y,h*z); inside=contains(pt); hits+=bool(inside); solid+=bool(inside); samples+=1
                    if not covered_point(pt,accepted,rounds): novel+=1; novel_solid+=bool(inside); fresh+=bool(inside)
            if cl+tol<=x<=ch-tol:
                common+=1
                # A single local trim at a joint is admissible; a hole, a
                # continuous unsupported run or a predominantly partial core is not.
                if hits<7: failed=True; break
                if hits<8:
                    weak+=1; weak_run+=1
                    if weak_run>1: failed=True; break
                else: weak_run=0
            if hits==9 and fresh and not any(contains(at(x,y,z)) for y,z in ((w/2+.5,0),(-w/2-.5,0),(0,h/2+.5),(0,-h/2-.5))): clean+=1
        min_novel=3 if cap_only else max(3,samples*.025)
        min_fill=.30 if cap_only else .72
        if failed or not samples or weak>max(1,common*.08) or solid<.78*samples or novel<min_novel or novel_solid<max(3,min_fill*novel): continue
        if not anchors and (novel<.80*samples or clean<2): continue
        # Do not replace different sections or count overlapping material as new.
        expected=L*w*h*novel_solid/samples
        verified=None
        if validate is not None:
            verified=validate(cand,expected)
            if verified is None: continue
        accepted=others+[cand]
        item={'before_segments_mm':[d[2] for d in anchors],'after_segment_mm':cand[2],'section_mm':[a,b],'before_mm':round(oldlength,2),'after_mm':round(L,2),'novel_solid_mm3_estimate':expected,'mode':'continuidad entre caras opuestas (candidata)'}
        if verified is not None: item['novel_solid_mm3_verified']=verified
        proposals.append(item)
    return accepted,proposals



def review_data(app, diagnostic=None, special=None, prefabricated=None):
    cat=read_catalog(); bodies=design_bodies(app)
    profile_sections=set()
    for material in cat:
        if linear_material_kind(material)!='profile': continue
        section=material_section(material)
        if section and section[0]=='rect': profile_sections.add(section[1:])
    report=['Catalogo general: %s materiales. Sin empresas ni existencias.'%len(cat), 'Visibles: %s | Ocultos excluidos: %s'%(sum(v for _,v,_ in bodies),sum(not v for _,v,_ in bodies))]
    grouped=defaultdict(float); uncertain=False; visual=defaultdict(list); breakdown=defaultdict(list)
    report.append(history_diagnostic(app))
    if special is None: special=[]
    if prefabricated is None: prefabricated=[]
    for body,visible,name in bodies:
        if not visible: continue
        entry={'body':name,'mode':'pending','sierra_origin':saw_read_origin(body)}
        before_count=sum(len(r) for r in breakdown.values())
        if diagnostic is not None: diagnostic.append((body,entry))
        try: clipped=isolated_clipped_round(body)
        except Exception as exc:
            clipped=None
            report.append('Recorrido redondo independiente no verificado [%s]: %s'%(name,exc))
        if clipped:
            a,l,segs=clipped
            key=('round',a,0,False)
            grouped[key]+=l
            breakdown[key].append((name,'Varilla doblada (recorrido desarrollado)',l,1))
            visual[key].extend(segs)
            entry.update(mode='isolated_clipped_round',diameter_mm=a,developed_length_mm=l,segments_mm=segs)
            report.append('Varilla independiente [%s]: Ø%s x %s mm desarrollados.'%(name,a,l))
            continue
        try: g=geometry(body,profile_sections)
        except Exception: g=None
        if g:
            entry.update(mode='simple',section=list(g))
            shape,a,b,l=g
            flat=shape=='rect' and l>=a*1.5 and short_solid_flat(a,b,l)
            key=(shape+(':flat' if flat else ''),round(a,2),round(b,2),False); grouped[key]+=l
            breakdown[key].append((name,'Pletina candidata (maciza)' if flat else 'Recto',l,1))
            try:
                box=body.orientedMinimumBoundingBox
                axis=min(((box.length,box.lengthDirection),(box.width,box.widthDirection),(box.height,box.heightDirection)),key=lambda x:abs(x[0]*10-l))[1]
                center=tuple(x*10 for x in xyz(box.centerPoint)); axis=xyz(axis)
                visual[key].append(tuple(tuple(center[k]+sign*l/2*axis[k] for k in range(3)) for sign in (-1,1)))
            except Exception: pass
        else:
            try: thickness=folded_sheet_body(body)
            except Exception as exc:
                thickness=None
                report.append('Chapa plegada no verificada [%s]: %s'%(name,exc))
            if thickness is not None:
                item={'body':name,'thickness_mm':thickness,'kind':'Chapa doblada','quantity':1}
                try:
                    box=body.orientedMinimumBoundingBox
                    dimensions=sorted(round(d*10,1) for d in (box.length,box.width,box.height))
                    item['shape_signature']=dimensions+[round(body.volume*1000,1)]
                except Exception: pass
                entry.update(mode='prefabricated',prefabricated_piece=item)
                prefabricated.append(item)
                report.append('Chapa doblada [%s]: pieza completa de %.2f mm de espesor, 1 unidad.'%(name,thickness))
                continue
            entry['mode']='complex'
            body_verified=False; report.append('Analisis geometrico ampliado: '+name)
            if body.isSolid and not body.isSheetMetal:
                rv={}; rectv={}; details=[]; rounds,sides,errors=face_evidence(app,body,rv)
                for (a,l),q in rounds.items():
                    key=('round',a,0,True); grouped[key]+=l*q; breakdown[key].append((name,'Recto',l,q))
                bends,bend_visual,bend_pending=curved_evidence(body)
                for (a,l),q in bends.items():
                    key=('round',a,0,True); grouped[key]+=l*q; breakdown[key].append((name,'Curva desarrollada',l,q))
                for a,segs in bend_visual.items(): visual[('round',a,0,True)].extend(segs)
                if bends or bend_pending: report.append('Curvas: %s recuperadas; %s caras curvas pendientes.'%(sum(bends.values()),bend_pending))
                try:
                    routes=joined_round_routes(body)
                except Exception as exc:
                    routes=[]
                    report.append('Recorrido eliptico no verificado: '+str(exc))
                entry['joined_round_routes']=[{'diameter_mm':a,'length_mm':l,'segments_mm':segs} for a,l,segs in routes]
                for a,l,segs in routes:
                    key=('round',a,0,True)
                    grouped[key]+=l
                    breakdown[key].append((name,'Redondo unido (recorrido por el eje)',l,1))
                    visual[key].extend(segs)
                try:
                    rectangular_candidates(body,cat,details=details)
                    try:
                        discovered=[]
                        rectangular_candidates(body,cat,details=discovered,discover=True)
                        details.extend(discovered)
                    except Exception as exc:
                        report.append('Deteccion independiente limitada: '+str(exc))
                    details=profile_registry(details)
                    rects,rectv=rect_totals(details)
                except Exception as exc:
                    rects=Counter(); rectv={}; details=[]; report.append('Analisis rectangular no completado: '+str(exc))
                raw_pending=[]
                entry['rectangles_first_pass']=list(details)
                try:
                    extra,original,before,after=residual_recovery(body,cat,details,rv,raw_pending)
                    entry['residual_recovery']={'recovered':extra,'original_mm3':original*1000,'before_mm3':before*1000,'after_mm3':after*1000}
                    details=profile_registry(details+extra)
                    rects,rectv=rect_totals(details)
                    report.append('Segunda pasada [%s]: %s tramos recuperados.'%(name,len(extra)))
                    if original>0 and not (bends or bend_pending or routes):
                        report.append('Residuo de primera sustraccion [%s]: %.2f%% (antes %.2f%%); no es un porcentaje de material omitido.'%(name,100*after/original,100*before/original))
                except Exception as exc:
                    report.append('Segunda pasada no disponible: '+str(exc))
                round_envelopes={a:list(segs) for a,segs in rv.items()}
                for a,segs in bend_visual.items(): round_envelopes.setdefault(a,[]).extend(segs)
                for a,_,segs in routes: round_envelopes.setdefault(a,[]).extend(segs)
                plates=[]; additional=[]
                try:
                    plates=plate_candidates(body,details,round_envelopes)
                    details=profile_registry(details+plates)
                    rects,rectv=rect_totals(details)
                    report.append('Pletinas candidatas [%s]: %s'%(name,len(plates)))
                except Exception as exc: report.append('Pletinas no verificadas: '+str(exc))
                try:
                    additional,notices=add_supplemental_plates(body,details,round_envelopes)
                    # No changes to the V16 registry output. Extra candidates
                    # cannot remove or replace already recognised profiles.
                    details=details+additional
                    rects,rectv=rect_totals(details)
                    report.append('Piezas planas adicionales [%s]: %s'%(name,len(additional)))
                    report.extend(notices)
                except Exception as exc: report.append('Segunda deteccion plana no verificada: '+str(exc))
                # V19: independent plate search and blank length evidence.
                joined=[]; length_changes=[]
                try:
                    face_records=plate_face_records(body)
                    def actual_contains(p):
                        state=body.pointContainment(adsk.core.Point3D.create(*(x/10 for x in p)))
                        return state in (adsk.fusion.PointContainment.PointInsidePointContainment,adsk.fusion.PointContainment.PointOnPointContainment)
                    # Only extend recognized straight profiles, not estimated flat blanks.
                    profiles=[d for d in details if d not in plates and d not in additional]
                    corrected,length_changes=blank_length_candidates(face_records,profiles,actual_contains)
                    # Replace only the original recognized profile entries. Do not
                    # reinsert plate hypotheses previously rejected by the registry.
                    corrected_iter=iter(corrected)
                    updated=[d if d in plates or d in additional else next(corrected_iter) for d in details]
                    joined,notices=joined_plate_candidates(face_records,actual_contains,updated,round_envelopes)
                    details=updated+joined
                    rects,rectv=rect_totals(details)
                    entry['joined_plates']=joined; entry['blank_length_changes']=length_changes
                    report.append('Piezas planas unidas [%s]: %s'%(name,len(joined)))
                    report.extend(notices)
                    for change in length_changes:
                        report.append('Longitud de envolvente [%s]: %.2f -> %.2f mm (%s)'%(name,change['before_mm'],change['after_mm'],change['mode']))
                except Exception as exc:
                    report.append('Analisis adicional V19 no completado: '+str(exc))
                    rects,rectv=rect_totals(details)
                if plates or additional or joined or length_changes:
                    try:
                        final_volume,raw_pending=residual_final(body,details,rv)
                        entry['residual_final_mm3']=final_volume*1000
                    except Exception as exc:
                        report.append('Residuo final no recalculado: '+str(exc))
                # Only investigate actual uncovered residual; do not touch the
                # accepted V20 result of bodies already covered or curved.
                continuity=[]
                if details and raw_pending and not (bends or bend_pending or routes):
                    try:
                        if uncovered_segments(raw_pending,details,round_envelopes):
                            base_volume,base_edges,remaining=residual_final(body,details,rv,return_residual=True)
                            if base_volume>max(.001,body.volume*.001):
                                manager=adsk.fusion.TemporaryBRepManager.get()
                                def validate_candidate(candidate,expected_mm3):
                                    nonlocal remaining
                                    if remaining is None: return None
                                    try:
                                        new,removed,ok=subtract_profile(manager,remaining,temporary_profile(manager,candidate))
                                        # This volume must come from the still-unassigned
                                        # solid, not from already recognized intersecting bars.
                                        if not ok or removed*1000<max(1.,expected_mm3*.65): return None
                                        remaining=new; return removed*1000
                                    except Exception: return None
                                def solid_contains(p):
                                    state=body.pointContainment(adsk.core.Point3D.create(*(x/10 for x in p)))
                                    return state in (adsk.fusion.PointContainment.PointInsidePointContainment,adsk.fusion.PointContainment.PointOnPointContainment)
                                proposed,changes=solid_face_pair_recovery(plate_face_records(body),details,solid_contains,round_envelopes,plates+additional+joined,validate_candidate)
                                if changes:
                                    final_volume,final_edges=residual_final(body,proposed,rv)
                                    expected=sum(c['novel_solid_mm3_verified'] for c in changes)/1000
                                    # Verify the full final result independently. Small
                                    # geometric tolerance differences are allowed, not loss
                                    # of a previously attributed member.
                                    if base_volume-final_volume>=max(.001,expected*.95):
                                        details=proposed; raw_pending=final_edges; continuity=changes
                                        rects,rectv=rect_totals(details)
                                        entry['residual_final_mm3']=final_volume*1000
                                        entry['continuity_recovery']={'before_mm3':base_volume*1000,'after_mm3':final_volume*1000,'changes':changes}
                                        report.append('Continuidad V21 [%s]: %s candidatos; residuo %.2f -> %.2f mm3.'%(name,len(changes),base_volume*1000,final_volume*1000))
                                        for change in changes: report.append('Continuidad candidata [%s] %s: %.2f -> %.2f mm'%(name,'x'.join(number_text(x) for x in change['section_mm']),change['before_mm'],change['after_mm']))
                                    else: report.append('Continuidad V21 [%s]: propuestas no validadas por resta; se mantiene V20.'%name)
                    except Exception as exc: report.append('Continuidad V21 no verificada [%s]: %s'%(name,exc))
                pending_edges=[]
                try:
                    pending_edges=uncovered_segments(raw_pending,details,round_envelopes)
                    visual['pending'].extend(pending_edges)
                except Exception as exc: report.append('Cobertura no verificada: '+str(exc))
                # Curved axes are covered by their sampled envelopes for contour
                # display only. Do not confuse a straight-only Boolean volume
                # with missing tube length or a complete volume certificate.
                if bends or bend_pending or routes:
                    report.append('Cobertura [%s]: %s curvas medidas; %s recorridos elipticos; %s caras curvas sin resolver. Residuo volumetrico no evaluable (curvas y recorridos no restados); %s segmentos de contorno fuera de envolventes.'%(name,sum(bends.values()),len(routes),bend_pending,len(pending_edges)))
                    entry['residual_volume_status']='not_evaluable_curves_or_routes_not_subtracted'
                else:
                    report.append('Contornos pendientes finales [%s]: %s segmentos (estimacion).'%(name,len(pending_edges)))
                # J45: clear only the initial complex-body warning when an
                # independent stock envelope corroborates the final measurement.
                if len(details)==1 and not (rounds or bends or bend_pending or routes or plates or additional or joined or continuity or pending_edges or errors):
                    try:
                        proof=independent_rectangular_stock(body,profile_sections)
                        body_verified=review_stock_agrees(proof,details[0])
                    except Exception as exc:
                        report.append('Verificacion final no disponible [%s]: %s'%(name,exc))
                entry['final_measurement_verified']=body_verified
                if body_verified: report.append('Medicion final verificada: '+name)
                for a,segs in rv.items(): visual[('round',a,0,True)].extend(segs)
                for detail in details:
                    a,b,seg,n,w,h=detail; length=round(distance(*seg),2)
                    kind='Pieza plana unida (candidata)' if detail in joined else 'Pieza plana adicional (envolvente)' if detail in additional else 'Pletina candidata' if detail in plates else 'Recto (continuidad candidata)' if any(change['after_segment_mm']==seg for change in continuity) else 'Recto (envolvente de corte)' if any(change['after_segment_mm']==seg for change in length_changes) else 'Recto'
                    flat=kind.startswith(('Pletina','Pieza plana'))
                    if not flat and b<=a/3 and length<=3*a:
                        try:
                            def flat_contains(p):
                                return body.pointContainment(adsk.core.Point3D.create(*(x/10 for x in p)))==adsk.fusion.PointContainment.PointInsidePointContainment
                            flat=short_solid_flat(a,b,length,seg,n,w,h,flat_contains)
                            if flat: kind='Pletina candidata (maciza)'
                        except Exception: pass
                    key=('rect:flat' if flat else 'rect',a,b,not body_verified or flat)
                    grouped[key]+=length; visual[key].append(seg); breakdown[key].append((name,kind,length,1))
                entry.update(rectangles_final=details,plates=plates,additional_plates=additional,straight_rounds=[{'diameter_mm':a,'length_mm':l,'quantity':q} for (a,l),q in rounds.items()],curved_rounds=[{'diameter_mm':a,'developed_length_mm':l,'quantity':q} for (a,l),q in bends.items()],straight_round_axes=[{'diameter_mm':a,'segments_mm':segs} for a,segs in rv.items()],curve_axes=[{'diameter_mm':a,'segments_mm':segs} for a,segs in bend_visual.items()],curve_faces_pending=bend_pending,face_errors=errors,plane_evidence=[{'dimensions_mm':k,'count':q} for k,q in sides.items()],raw_residual_segments_mm=raw_pending,pending_segments_mm=pending_edges)
                if sides: report.append('Caras planas (no equivalen a piezas): '+', '.join('%sx%s (%s)'%(a,b,q) for (a,b),q in sides.most_common(12)))
                if errors: report.append('Caras no analizadas: '+str(errors))
            if sum(len(r) for r in breakdown.values())==before_count or (not body.isSolid or body.isSheetMetal):
                # J43: recover a verified independent rectangular stock envelope
                # only after the existing detector has attributed no material.
                try:
                    recovered=independent_rectangular_stock(body,profile_sections)
                except Exception as exc:
                    recovered=None
                    report.append('Envolvente independiente no verificada [%s]: %s'%(name,exc))
                if recovered:
                    a,b,length,seg=recovered
                    key=('rect',a,b,False)
                    grouped[key]+=length; breakdown[key].append((name,'Recto (envolvente independiente verificada)',length,1))
                    visual[key].append(seg)
                    entry.update(mode='independent_rectangular_stock',section=['rect',a,b,length],recovered_segment_mm=seg,final_measurement_verified=True)
                    report.append('Perfil independiente recuperado [%s]: %s x %s x %s mm.'%(name,a,b,length))
                    continue
                item=unresolved_piece(body,entry); special.append(item); entry['special_piece']=item
                report.append('Pieza especial [%s]: %s; material de origen pendiente. No contabilizada como barra.'%(name,item['kind']))
                # Preserve all original contours; special pieces are not resolved.
                try:
                    special_edges=[]
                    for edge in body.edges:
                        ev=edge.evaluator; ok,start,end=ev.getParameterExtents()
                        if ok:
                            ok,pts=ev.getStrokes(start,end,.05)
                            if ok: special_edges.extend((tuple(v*10 for v in xyz(p)),tuple(v*10 for v in xyz(q))) for p,q in zip(pts,pts[1:]))
                    visual['special'].extend(special_edges)
                except Exception: pass
            if not body_verified:
                uncertain=True; report.append('Revisar medicion final: '+name)
    return cat,grouped,report,uncertain,visual,breakdown


# Temporary development-only export. No network writes, credentials or stock quantities.
DIAGNOSTIC_SCHEMA = 'ldhconnect-diagnostic-1'
DIAGNOSTIC_MESH_TRIANGLE_LIMIT = 250000
DIAGNOSTIC_FACE_LIMIT = 30000


def diagnostic_error(exc):
    # Redact URLs (including Firebase API keys) and authorization strings.
    msg=str(exc)
    msg=re.sub(r'https?://[^\s]+','[URL omitida]',msg)
    msg=re.sub(r'(?i)(bearer\s+|(?:idtoken|refreshtoken|apikey|authorization)\s*[:=]\s*)[^\s,;]+',r'\1[omitido]',msg)
    return msg


def diagnostic_path(ui,name):
    from datetime import datetime
    safe=re.sub(r'[^\w.-]+','_',str(name)).strip('._')[:75] or 'diseno'
    dialog=ui.createFileDialog()
    dialog.title='Guardar informe de pruebas LDHconnect'
    dialog.filter='JSON (*.json)'
    dialog.initialFilename='LDHconnect_'+VERSION+'_'+safe+'_'+datetime.now().strftime('%Y%m%d_%H%M%S')+'.json'
    if dialog.showSave()!=adsk.core.DialogResults.DialogOK: return None
    path=dialog.filename
    return path if path.lower().endswith('.json') else path+'.json'


def diagnostic_material(m):
    out={k:str(m.get(k,'')) for k in ('id','name','family','type','source_category','unit')}
    out.update(category= commercial_category(m),linear_kind=linear_material_kind(m) or '')
    return out


def diagnostic_xyz(p,scale=10):
    return [round(float(x)*scale,6) for x in xyz(p)]


def diagnostic_body(body,entry,budget):
    out=dict(entry)
    out['errors']=[]
    # Body geometry is the current BRep proxy geometry; coordinates are in mm.
    try:
        if not body.isValid or not body.isVisible:
            return {'body':entry.get('body',''),'errors':['Cuerpo no disponible o ya no visible al exportar. No se exporta su geometria.']}
    except Exception as exc:
        out['errors'].append('Visibilidad no verificable: '+diagnostic_error(exc)); return out
    try:
        out.update(solid=bool(body.isSolid),sheet_metal=bool(body.isSheetMetal),volume_mm3=body.volume*1000)
        box=body.orientedMinimumBoundingBox
        out['oriented_box']={'center_mm':diagnostic_xyz(box.centerPoint),'dimensions_mm':[box.length*10,box.width*10,box.height*10],'directions':[diagnostic_xyz(x,1) for x in (box.lengthDirection,box.widthDirection,box.heightDirection)]}
    except Exception as exc: out['errors'].append('Envolvente: '+diagnostic_error(exc))
    try:
        face_count=body.faces.count
        out['face_count']=face_count
        faces=[]
        for face in body.faces:
            if budget['faces']<=0: break
            budget['faces']-=1
            try:
                g=face.geometry
                f={'id':str(face.tempId),'surface':str(g.objectType),'area_mm2':face.area*100,'vertices_mm':[diagnostic_xyz(v.geometry) for v in face.vertices]}
                for attr in ('origin','center'):
                    try: f[attr+'_mm']=diagnostic_xyz(getattr(g,attr))
                    except Exception: pass
                for attr in ('normal','axis'):
                    try: f[attr]=diagnostic_xyz(getattr(g,attr),1)
                    except Exception: pass
                for attr in ('radius','majorRadius','minorRadius'):
                    try: f[attr+'_mm']=float(getattr(g,attr))*10
                    except Exception: pass
                f['edges']=[]
                for edge in face.edges:
                    try:
                        eg=edge.geometry
                        e={'type':str(eg.objectType),'length_mm':edge.length*10}
                        if edge.startVertex: e['start_mm']=diagnostic_xyz(edge.startVertex.geometry)
                        if edge.endVertex: e['end_mm']=diagnostic_xyz(edge.endVertex.geometry)
                        for attr in ('center','origin'):
                            try: e[attr+'_mm']=diagnostic_xyz(getattr(eg,attr))
                            except Exception: pass
                        try: e['radius_mm']=float(eg.radius)*10
                        except Exception: pass
                        try: e['normal']=diagnostic_xyz(eg.normal,1)
                        except Exception: pass
                        f['edges'].append(e)
                    except Exception as exc: f['edges'].append({'error':diagnostic_error(exc)})
                faces.append(f)
            except Exception as exc: faces.append({'error':diagnostic_error(exc)})
        out['faces']=faces
        if len(faces)<face_count: out['errors'].append('Limite de caras alcanzado; geometria analitica parcial.')
    except Exception as exc: out['errors'].append('Caras: '+diagnostic_error(exc))
    try:
        if budget['triangles']<=0: raise ValueError('Limite global de triangulos alcanzado')
        mesh=body.meshManager.displayMeshes.bestMesh
        if not mesh: raise ValueError('Malla de visualizacion no disponible')
        indices=list(mesh.nodeIndices)
        triangles=len(indices)//3
        if triangles>budget['triangles']: raise ValueError('Malla omitida por limite global (%s triangulos)'%triangles)
        coords=[round(float(v)*10,5) for v in mesh.nodeCoordinatesAsDouble]
        if not coords or not indices or len(coords)%3 or len(indices)%3 or min(indices)<0 or max(indices)>=len(coords)//3:
            raise ValueError('Malla de visualizacion incompleta')
        budget['triangles']-=triangles
        out['display_mesh']={'xyz_mm_flat':coords,'triangle_indices_zero_based':indices,'triangles':triangles,'note':'Malla aproximada del cuerpo segun la API de Fusion; no es BRep exacto.'}
    except Exception as exc: out['errors'].append('Malla: '+diagnostic_error(exc))
    return out


def diagnostic_payload(review):
    from datetime import datetime, timezone
    app=review.app
    budget={'triangles':DIAGNOSTIC_MESH_TRIANGLE_LIMIT,'faces':DIAGNOSTIC_FACE_LIMIT}
    rows=[]
    for i,(dd,mm,options,total) in enumerate(review.rows):
        detail=review.detail_rows.get('detail_'+str(i))
        idx=dd.selectedItem.index if dd.selectedItem else 0
        prefab=review.prefabricated_rows.get(str(i))
        label=detail[1] if detail else prefab['body'] if prefab else 'Manual'
        exact=[]
        if detail:
            # Reuse the list ordering: actual dropdown labels identify exact matches.
            exact=[diagnostic_material(m) for j,m in enumerate(options,1) if dd.listItems.item(j).name.startswith('[Exacto] ')]
        row={'label':label,'selected_material':diagnostic_material(options[idx-1]) if 0<idx<=len(options) else None,'exact_matches':exact,'detail_by_body':[]}
        if prefab:
            row.update(geometric_quantity=total,edited_quantity_text=str(mm.value),prefabricated_piece=prefab)
        else:
            row.update(geometric_total_mm=total,edited_total_mm_text=str(mm.value))
        if detail:
            row['detail_by_body']=[{'body':n,'kind':k,'length_mm':l,'quantity':q} for n,k,l,q in detail[3]]
        if idx==len(options)+1:
            row['manual_name']=review.manual_names[str(i)].value
        if str(i) in review.split_rows:
            entry=review.split_rows[str(i)]
            row['split_selected_mm']=[float(length) for ctl,length in entry['checks'] if ctl.value]
            row['split_material_index']=entry['dd'].selectedItem.index
            row['split_manual_name']=entry['manual'].value
        hl=review.highlight_rows.get('highlight_'+str(i))
        if hl: row.update(highlight_segments_mm=hl[0],highlight_rgba=hl[1])
        rows.append(row)
    bodies=[diagnostic_body(body,entry,budget) for body,entry in review.diagnostic_bodies]
    return {'schema':DIAGNOSTIC_SCHEMA,'version':VERSION,'generated_utc':datetime.now(timezone.utc).isoformat(),'fusion_version':str(getattr(app,'version','')),'design':str(app.activeDocument.name),'concept_name':str(review.name.value),'units':'mm, mm2, mm3','review_confirmed':bool(review.confirm.value),'uncertain':bool(review.uncertain),'report':[diagnostic_error(line) for line in review.report.splitlines()],'materials_catalog_metadata_only':[diagnostic_material(m) for m in review.cat],'rows':rows,'visible_bodies':bodies,'cut_color_report':getattr(review,'cut_color_report',{}),'pending_contours_mm':review.visual.get('pending',[]),'special_pieces':review.special,'legend':[{'section':k,'label':l,'color':n,'rgba':c} for k,l,n,c in review.legend],'limits':{'faces':DIAGNOSTIC_FACE_LIMIT,'triangles':DIAGNOSTIC_MESH_TRIANGLE_LIMIT},'notes':['Solo geometria visible analizada; las cantidades de stock, credenciales e historial completo no se exportan.','Los segmentos graficos de curvas no son longitudes de corte.','Las pletinas y tramos combinados son candidatos, no piezas certificadas.','Los contornos pendientes son una estimacion.']}


def save_diagnostic(path,payload):
    # No partial report is presented as saved if serialization fails.
    import tempfile
    tmp=None
    try:
        with tempfile.NamedTemporaryFile(mode='w',encoding='utf-8',dir=os.path.dirname(os.path.abspath(path)),prefix='.ldhdiag_',suffix='.tmp',delete=False) as f:
            tmp=f.name
            json.dump(payload,f,ensure_ascii=False,separators=(',',':'),allow_nan=False)
        os.replace(tmp,path)
    finally:
        if tmp and os.path.exists(tmp): os.remove(tmp)


def commercial_category(material):
    """LDH category semantics, preserving published family and original type.
    Legacy hardware may have type=hierro in Stock; family/category takes precedence.
    Unknown categories are never guessed to be linear merely from dimensions.
    """
    fam=norm(material.get('family','')).strip()
    explicit=norm(' '.join(str(material.get(k,'') or '') for k in ('source_category','category','cat','type')))
    name=norm(material.get('name',''))
    meta=explicit+' '+fam
    if 'prefabricad' in meta: return 'Prefabricados'
    hardware=('ferreter','contera','tornill','arandel','tuerc','broca','disco','remache','brida','rueda','bisagra','consum','accesorio')
    if any(k in meta for k in hardware): return 'Ferreteria'
    if any(k in meta for k in ('pintur','disolvente','barniz')): return 'Pintura'
    if any(k in meta for k in ('tablero','aglomerado','melamina','madera')): return 'Tableros'
    if any(k in fam for k in ('chapa','malla')) or 'chapa' in explicit: return 'Chapas'
    if any(k in fam for k in ('perfiler','estructural','pletina','macizo','tubo','angulo','varilla','guia','redondo','perfil','pds')): return 'Hierro'
    # Match the legacy Ferreteria identification used by Configuracion when
    # the published family/category is missing or uninformative.
    if any(k in name for k in hardware): return 'Ferreteria'
    if 'hierro' in explicit: return 'Hierro'
    return 'Sin clasificar'

def is_prefabricated_stock(material):
    unit=re.sub(r'[^a-z0-9]','',norm(material.get('unit','')))
    return commercial_category(material)=='Prefabricados' and unit in ('u','ud','uds','und','unds','unidad','unidades','pieza','piezas')


def linear_material_kind(material):
    """Positive admission: a compatible family AND a linear supply unit.
    Never offer an accessory sold by units as millimetres, even manually.
    """
    if commercial_category(material)!='Hierro': return None
    u=re.sub(r'[^a-z0-9]','',norm(material.get('unit','')))
    if u not in ('barra','barras','mm','milimetro','milimetros','m','ml','mlineal','mlineales','metro','metros','metrolineal','metroslineales','mls'): return None
    fam=norm(material.get('family','')).strip()
    if 'pletina' in fam: return 'flat'
    if any(k in fam for k in ('perfiler','estructural','macizo','tubo','angulo','varilla','guia','redondo','perfil','pds')): return 'profile'
    return None


def choices_for(cat, shape=None,a=0,b=0,flat_evidence=False):
    eligible=[m for m in cat if linear_material_kind(m)]
    candidates=[m for m in eligible if matching(m,shape,a,b)] if shape else []
    preferred='flat' if shape=='rect' and (flat_evidence or b<=10.01) else 'profile'
    candidates.sort(key=lambda m:linear_material_kind(m)!=preferred)
    return candidates,candidates+[m for m in eligible if m not in candidates]

def catalog_option_label(material):
    return ' | '.join((material['name'],material['family'],material['unit']))

def saved_material_index(options,record):
    mid=record.get('id')
    if mid:
        for index,material in enumerate(options,1):
            if material['id']==mid or mid in material.get('alias_ids',()): return index
    identity=record.get('catalog_key')
    if identity:
        for index,material in enumerate(options,1):
            if list(catalog_key(material))==identity: return index
    return 0

def habitual_path(key):
    import hashlib
    import sys
    if os.name=='nt':
        root=Path(os.environ.get('LOCALAPPDATA') or Path.home()/'AppData'/'Local')
    elif sys.platform=='darwin':
        root=Path.home()/'Library'/'Application Support'
    else:
        root=Path(os.environ.get('XDG_DATA_HOME') or Path.home()/'.local'/'share')
    digest=hashlib.sha256(json.dumps(key,ensure_ascii=False).encode('utf-8')).hexdigest()
    return root/'LDHconnectV2'/'materiales-habituales-v1'/(digest+'.json')

def read_habitual(key):
    try:
        record=json.loads(habitual_path(key).read_text(encoding='utf-8'))
        return record if isinstance(record,dict) else {}
    except (OSError,ValueError):
        return {}

def write_habitual(key,material):
    path=habitual_path(key)
    path.parent.mkdir(parents=True,exist_ok=True)
    save_diagnostic(str(path),{'id':material['id'],'catalog_key':catalog_key(material)})

def habitual_prefabricated_key(item):
    # Keep similarly named parts apart when their geometry differs.
    if 'shape_signature' not in item: return None
    body=item['body'].rsplit(' / ',1)[-1]
    name=catalog_text(re.sub(r'\s*\(\d+\)$','',body))
    return ('prefabricado',name,item['thickness_mm'],item['shape_signature'])

def review_heading(inputs,identifier,title,description=None):
    heading=inputs.addTextBoxCommandInput(identifier,'','',2 if description else 1,True)
    heading.isFullWidth=True
    subtitle='<br />'+escape(description) if description else ''
    heading.formattedText='<b>'+escape(title)+'</b>'+subtitle
    return heading

def review_number(value):
    return format(value,',.3f').rstrip('0').rstrip('.').translate(str.maketrans(',.','.,'))

def joint_candidates(entries):
    # Prototype: rectangular, orthogonal runs in the same fused body only.
    result=[]
    for entry in entries:
        runs=entry.get('rectangles_final',[])
        for i,a in enumerate(runs):
            for j in range(i+1,len(runs)):
                b=runs[j]
                A,B=a[2]; C,D=b[2]
                if distance(A,B)<1e-8 or distance(C,D)<1e-8: continue
                u=unit3(sub3(B,A)); v=unit3(sub3(D,C))
                if not u or not v or abs(dot(u,v))>0.02: continue
                delta=sub3(C,A); t=dot(delta,u); w=-dot(delta,v)
                P=tuple(A[k]+t*u[k] for k in range(3)); Q=tuple(C[k]+w*v[k] for k in range(3))
                la=distance(A,B); lb=distance(C,D); tol=max(a[0],a[1],b[0],b[1])/2+0.5
                if distance(P,Q)>0.5 or not (-tol<=t<=la+tol and -tol<=w<=lb+tol): continue
                end_a=min(abs(t),abs(t-la))<=tol; end_b=min(abs(w),abs(w-lb))<=tol
                if not (end_a or end_b): continue
                result.append({'body':entry['body'],'a':i+1,'b':j+1,'point_mm':P,'segment_a':a[2],'segment_b':b[2],'corner_candidate':end_a and end_b,'choice':0})
    return result

def compound_origin_models(bodies):
    models={}; seen=set()
    for body,entry in bodies:
        if not body.isSolid: continue
        name=entry['body']; origin=entry.get('sierra_origin')
        if not origin or not origin.get('id') or not origin.get('name'):
            raise ValueError('Cuerpo visible sin procedencia SIERRA: '+name+'. Completa el despiece u oculta los otros modelos.')
        if name in seen: raise ValueError('Nombre de cuerpo repetido: '+name+'. Renombra para identificar los tramos sin ambiguedad.')
        seen.add(name)
        oid=origin['id']; model=models.setdefault(oid,{'name':origin['name'],'bodies':[]})
        if model['name']!=origin['name']: raise ValueError('Nombres contradictorios para una procedencia SIERRA.')
        model['bodies'].append((body,entry))
    return dict(sorted(models.items(),key=lambda x:(x[1]['name'].casefold(),x[0])))

# Despiece overlays are temporary, never native body appearances.
_REVIEW_GRAPHICS_ID='Roman_LDHconnectV2_Despiece_preview_J91'
_review_sessions=[]

def review_delete_graphics(group,app):
    if group is None: return True
    try:
        if not group.isValid: return True
        group.isVisible=False
    except Exception as exc:
        app.log('LDH Despiece: ocultar grupo: '+str(exc))
    try:
        for i in range(group.count-1,-1,-1):
            try:
                child=group.item(i)
                if child is not None and child.isValid:
                    child.isVisible=False
                    child.deleteMe()
            except Exception as exc:
                app.log('LDH Despiece: limpiar elemento: '+str(exc))
        if not group.isValid: return True
        if group.deleteMe(): return True
        if not group.isValid: return True
    except Exception as exc:
        app.log('LDH Despiece: borrar grupo: '+str(exc))
    return False

def review_clear_root(root,app):
    # Never remove graphics owned by SIERRA, NESTRA, stickers or other add-ins.
    try:
        groups=root.customGraphicsGroups
        for i in range(groups.count-1,-1,-1):
            group=groups.item(i)
            if group is not None and group.isValid and group.id==_REVIEW_GRAPHICS_ID:
                review_delete_graphics(group,app)
    except Exception as exc:
        app.log('LDH Despiece: limpieza de grupos: '+str(exc))

def review_clear_open_documents(app):
    for i in range(app.documents.count):
        try:
            doc=app.documents.item(i)
            design=adsk.fusion.Design.cast(doc.products.itemByProductType('DesignProductType'))
            if design: review_clear_root(design.rootComponent,app)
        except Exception as exc:
            app.log('LDH Despiece: limpieza de documento: '+str(exc))
    try: app.activeViewport.refresh()
    except Exception: pass

class Review:
    def __init__(self,command,app):
        self.app=app; self.command=command; self.rows=[]; self.manual_count=0; self.manual_names={}; self.split_rows={}; self.row_groups={}
        self.common_doc=app.activeDocument
        self.common_design=adsk.fusion.Design.cast(app.activeProduct)
        self.common_busy=False
        self.diagnostic_bodies=[]; self.special=[]; self.prefabricated_rows={}
        self.habitual_rows={}
        self.row_labels={}
        prefabricated=[]
        cat,grouped,report,self.uncertain,raw_visual,breakdown=review_data(app,self.diagnostic_bodies,self.special,prefabricated)
        grouped,self.visual,breakdown,flags=consolidate_review(grouped,raw_visual,breakdown,cat)
        self.visual['pending']=raw_visual.get('pending',[]); self.visual['special']=raw_visual.get('special',[])
        self.graphics=None; self.highlight_rows={}; self.detail_rows={}; self.legend=[]
        self.graphics_root=adsk.fusion.Design.cast(app.activeProduct).rootComponent
        self.graphics_pending=[]; self.graphics_closed=False; self.graphics_busy=False
        review_clear_root(self.graphics_root,app)
        _review_sessions.append(self)
        inputs=command.commandInputs
        self.cat=cat; self.report='\n'.join(report)
        self.overview=review_heading(inputs,'summary','Despiece de materiales · LDHconnect '+VERSION,report[1])
        envio=inputs.addGroupCommandInput('concept_actions','Concepto y envío')
        envio.isExpanded=True
        self.name=envio.children.addStringValueInput('concept_name','Nombre del concepto',app.activeDocument.name)
        self.confirm=envio.children.addBoolValueInput('confirm_review','He revisado medidas, omisiones y piezas especiales',True,'',False)
        self.omission_status=envio.children.addTextBoxCommandInput('omission_status','Omisiones','',4,True)
        self.omission_status.isFullWidth=True
        envio.children.addBoolValueInput('save_concept_json','Guardar concepto LDH (JSON)',False,'',False)
        self.common_include_3d=envio.children.addBoolValueInput('common_include_3d','Incluir 3D en prueba local',True,'',True)
        envio.children.addBoolValueInput('common_pilot_send','Probar envío completo (local)',False,'',False)
        review_heading(envio.children,'common_pilot_info','Prueba de almacenamiento común','Para probar con o sin 3D, pulsa Probar envío completo (local). Enviar a LDH (solo receta) abre Configuración habitual, sin planos ni 3D. Se abre Configuración de desarrollo con los planos. No guarda conceptos en la nube.')
        envio.children.addBoolValueInput('export_diag_top','Guardar informe tecnico (JSON)',False,'',False)
        # Compound export is opt-in. The ordinary review and colors are unchanged.
        self.compound_models={}
        self.compound_error=''
        self.compound_enabled=None
        try:
            self.compound_models=compound_origin_models(self.diagnostic_bodies)
        except ValueError as exc:
            self.compound_error=str(exc)
        if len(self.compound_models)>=2:
            self.compound_enabled=envio.children.addBoolValueInput('compound_export','Concepto variable compuesto (por modelo SIERRA)',True,'',True)
            group=envio.children.addGroupCommandInput('compound_models','Modelos disponibles para LDH')
            group.isExpanded=True
            for i,(oid,model) in enumerate(self.compound_models.items()):
                review_heading(group.children,'compound_model_'+str(i),model['name'],str(len(model['bodies']))+' cuerpos | Una receta por unidad')
            review_heading(group.children,'compound_catalog_info','Catalogo de modelos','Las unidades y modelos activos se eligen en Agenda o Calculo LDH.')
            self.compound_model_group=group
        elif self.compound_error:
            review_heading(envio.children,'compound_unavailable','Envio compuesto no disponible',self.compound_error)
        # One row per compatible section/family, independent of body type.
        # Keep the uncertainty flag and original detail, and red for pending.
        sections=sorted(grouped)
        colors={key:profile_color(i) for i,key in enumerate(sections)}
        if sections:
            review_heading(inputs,'linear_heading','Materiales lineales')
        for (shape,a,b,family),total in sorted(grouped.items()):
            key=(shape,a,b,family); uncertain=flags[key]
            label=('Ø'+number_text(a) if shape=='round' else number_text(a)+'x'+number_text(b))
            idx=str(len(self.rows)); color_name,color=colors[key]
            records=breakdown.get(key,[])
            flat_evidence=family=='flat'
            if flat_evidence: label=('Pletina preferente / perfil '+label if b<=10.01 else 'Pletina / chapa '+label)
            exact,options=choices_for(cat,shape,a,b,flat_evidence)
            compatible=[m for m in options if matching(m,shape,a,b)]
            ambiguous=len({linear_material_kind(m) for m in compatible})>1
            info=('Seccion compatible con perfil y pletina; confirma familia' if ambiguous else 'Pieza plana candidata: confirma material comercial' if flat_evidence else None)
            title=label.replace('x','×')
            if ambiguous: info+=' | Preferencia: '+('pletina' if flat_evidence or b<=10.01 else 'rectangular')
            if uncertain: title+=' · Revisar'
            self.add_row(inputs,title,total,exact,options,info,habitual_key=key)
            group=self.row_groups[idx]
            self.detail_rows['detail_'+idx]=(idx,label,total,records)
            group.children.addBoolValueInput('detail_'+idx,'Detalle (%s tramos)'%sum(r[3] for r in records),False,'',False)
            segments=self.visual.get(key,[])
            if segments:
                self.highlight_rows['highlight_'+idx]=(segments,color)
                group.children.addBoolValueInput('highlight_'+idx,'Ver tramos',False,'',False)
            if records and sum(r[3] for r in records)>1:
                group.children.addBoolValueInput('split_'+idx,'Separar tramos / asignar otro material',False,'',False)
            self.legend.append((key,label,color_name,color))
        if prefabricated:
            review_heading(inputs,'prefabricated_heading','Prefabricados / piezas dobladas')
            options=[m for m in cat if is_prefabricated_stock(m)]
            for item in prefabricated:
                body=item['body']
                exact=[m for m in options if material_name_key(m['name'])==material_name_key(body.rsplit(' / ',1)[-1])]
                self.add_row(inputs,body+' · Chapa doblada',1,exact,options,prefabricated=item,
                             habitual_key=habitual_prefabricated_key(item))
        if self.special:
            sg=inputs.addGroupCommandInput('special_pieces','Piezas especiales pendientes (%s)'%len(self.special))
            sg.isExpanded=False
            lines=[]
            for item in self.special:
                dims=' × '.join(number_text(v) for v in item.get('box_mm',[]))
                extra=(' | Triángulo '+ ' / '.join(number_text(v) for v in item['triangle_sides_mm'])+' mm; extrusión '+number_text(item['extrusion_mm'])+' mm') if 'triangle_sides_mm' in item else ''
                lines.append(item['body']+' · '+item['kind']+' · '+dims+' mm'+extra)
            details=sg.children.addTextBoxCommandInput('special_info','','\n'.join(lines)+'\nPendientes de identificar y contabilizar.',min(12,len(lines)+2),True)
            details.isFullWidth=True
            sg.children.addBoolValueInput('show_special','Ver piezas especiales en Fusion',False,'',False)
        manual=inputs.addGroupCommandInput('manual_inputs','Correcciones manuales')
        manual.isExpanded=False
        self.manual_inputs=inputs
        manual.children.addBoolValueInput('add_manual','Añadir fila manual',False,'',False)
        tools=inputs.addGroupCommandInput('review_tools','Herramientas de revisión')
        tools.isExpanded=False
        tools.children.addBoolValueInput('show_all','Ver todos los perfiles',False,'',False)
        tools.children.addBoolValueInput('show_pending','Ver contornos pendientes',False,'',False)
        tools.children.addBoolValueInput('show_legend','Leyenda de colores',False,'',False)
        tools.children.addBoolValueInput('show_diag','Diagnóstico técnico',False,'',False)
        tools.children.addBoolValueInput('export_diag','Exportar informe de pruebas',False,'',False)
        self.joints=[]
        self.joint_updating=False
        try:
            self.joints=joint_candidates([entry for _,entry in self.diagnostic_bodies])
            joint_group=inputs.addGroupCommandInput('joint_test','PRUEBA · Definir uniones (%s candidatos)'%len(self.joints))
            joint_group.isExpanded=False
            ch=joint_group.children
            ch.addTextBoxCommandInput('joint_help','','A = azul; B = naranja. Selecciona un encuentro y decide la unión. Prueba visual: las decisiones no cambian cortes ni modelo y NO se envian a LDH. Exporta la revision antes de cerrar.',3,True)
            self.joint_select=ch.addDropDownCommandInput('joint_select','Encuentro',adsk.core.DropDownStyles.TextListDropDownStyle)
            self.joint_select.listItems.add('Seleccionar encuentro',True,'')
            for i,j in enumerate(self.joints):
                self.joint_select.listItems.add('%02d | %s | tramos %s / %s'%(i+1,j['body'],j['a'],j['b']),False,'')
            self.joint_choice=ch.addDropDownCommandInput('joint_choice','Solución manual',adsk.core.DropDownStyles.TextListDropDownStyle)
            for i,label in enumerate(('Pendiente','Recta · A pasante','Recta · B pasante','Inglete · revisar orientación','No es unión')):
                self.joint_choice.listItems.add(label,i==0,'')
            self.joint_choice.isEnabled=False
            ch.addBoolValueInput('joint_show','Localizar encuentro',False,'',False)
            ch.addBoolValueInput('joint_export','Exportar revisión JSON',False,'',False)
        except Exception as exc:
            self.report += "\nRevision experimental de uniones no disponible: "+str(exc)
        command.setDialogInitialSize(730,690)
        command.okButtonText='Enviar a LDH (solo receta)'
        command.isExecutedWhenPreEmpted=False
        self.restore_assignments()
        self.refresh_overview()
        cut_colors=inputs.addGroupCommandInput('cut_colors','GRUPOS DE CORTE LDH')
        cut_colors.isExpanded=True
        self.cut_color_enabled=cut_colors.children.addBoolValueInput('cut_color_enabled','Colorear piezas equivalentes',True,'',True)
        cut_colors.children.addBoolValueInput('cut_color_refresh','Actualizar colores',False,'',False)
        cut_colors.children.addBoolValueInput('cut_color_legend','Identificar grupos de corte',False,'',False)
        cut_colors.children.addBoolValueInput('cut_color_restore','Restaurar colores originales',False,'',False)
        self.cut_color_status=cut_colors.children.addTextBoxCommandInput('cut_color_status','','Vincula los materiales para ver los grupos.',3,True)
        self.cut_color_legend=[]
        try: self.refresh_cut_colors()
        except Exception as exc: self.cut_color_status.text='Vista de colores no disponible: '+str(exc)[:100]

    def show_joint(self):
        i=self.joint_select.selectedItem.index-1 if self.joint_select.selectedItem else -1
        if i<0: return
        j=self.joints[i]; p=j['point_mm']
        marker=[(tuple(p[k]-(18 if k==axis else 0) for k in range(3)),tuple(p[k]+(18 if k==axis else 0) for k in range(3))) for axis in range(3)]
        self.highlight([],all_groups=[([j['segment_a']],(40,140,255,255)),([j['segment_b']],(239,128,20,255)),(marker,(230,40,40,255))])
    def joint_changed(self,identifier):
        if self.joint_updating or identifier not in ('joint_export','joint_select','joint_choice','joint_show'): return
        i=self.joint_select.selectedItem.index-1 if self.joint_select.selectedItem else -1
        if identifier=='joint_export': self.export_diagnostic(); return
        if identifier=='joint_select':
            self.joint_choice.isEnabled=i>=0
            self.joint_updating=True
            try: self.joint_choice.listItems.item(self.joints[i]['choice'] if i>=0 else 0).isSelected=True
            finally: self.joint_updating=False
        if i<0: return
        if identifier=='joint_choice': self.joints[i]['choice']=self.joint_choice.selectedItem.index
        self.show_joint()
    def refresh_cut_colors(self):
        if self.graphics_closed or self.graphics_busy: return
        self.graphics_busy=True
        try: self._refresh_cut_colors()
        finally:
            self.graphics_busy=False
            if self.graphics_closed: self.clear_graphics()

    def _refresh_cut_colors(self):
        if not hasattr(self,'cut_color_enabled') or not self.cut_color_enabled.value: return
        self.clear_graphics()
        self.cut_color_legend=[]
        tags={}; locations={}; payload_error=False
        try:
            concept=self.payload(include_geometry=True,require_confirm=False)['concepts'][0]
            tags=shared_cut_groups(concept.get('cutGeometryV1',{}),concept.get('cutsV1',{}))
            locations=getattr(self,'_cut_color_locations',{})
        except Exception:
            payload_error=True
        if self.graphics_closed: return
        self.new_graphics()
        counts=Counter(); failures=[]; records=[]
        names=Counter(e.get('body') for _,e in self.diagnostic_bodies)
        for body,entry in self.diagnostic_bodies:
            if not body.isValid or not body.isVisible: continue
            name=entry.get('body','')
            target=locations.get(name) if names[name]==1 else None
            tag=tags.get(target)
            if not tag or not tag[1]: tag=None
            descriptors=[]; signature=None
            try:
                if body.isSolid and body.lumps.count==1:
                    descriptor=saw_stock_descriptor(body)
                    if descriptor: descriptors=[descriptor]
                    else: descriptors=short_stock_descriptors(body)
            except Exception: pass
            # Compare actual geometry even when one member has no verified
            # purchasing assignment. Full-body signature is visual only.
            try:
                if body.lumps.count==1: signature=saw_preview_signature(body.lumps.item(0))
            except Exception: pass
            records.append({'body':body,'name':name,'target':target,'tag':tag,'descriptors':descriptors,'signature':signature})
        families=preview_visual_families(records)
        used_colors={v[1] for v in tags.values() if v[1]}
        spare=iter(x for x in CUT_GROUP_PALETTE if x not in used_colors)
        provisional_count=verified_count=q=conflicts=0
        color_report=[]
        for family in families:
            known={r['tag'] for r in family if r['tag']}
            if len(known)==1:
                identifier,color=next(iter(known)); label=next(r['target'][0] for r in family if r['tag'])
            else:
                q+=1; identifier='Q%02d'%q; color=next(spare,'#a0a0a0'); label='Pendiente de verificar'
                if len(known)>1: conflicts+=1; label='Coincidencia visual; grupos LDH distintos'
            for record in family:
                body=record['body']; name=record['name']; linked=bool(record['tag'] and len(known)==1)
                report={'body':name,'group':identifier,'color':color,'verified':linked,'origin':saw_read_origin(body)}
                try:
                    if self.graphics_closed: return
                    if not body.isValid or not body.isVisible: continue
                    report['renderer']=preview_draw_body(self.graphics,body,color)
                    counts[(label,identifier,color)]+=1
                    if linked: verified_count+=1
                    else: provisional_count+=1
                except Exception as exc:
                    report['error']=diagnostic_error(exc)
                    failures.append(name+': '+report['error'])
                color_report.append(report)
        self.cut_color_report={'bodies':color_report,'failures':failures,'conflicting_families':conflicts}
        self.cut_color_legend=['%s | %s | %s | %d piezas'%(tag,label,color,q) for (label,tag,color),q in sorted(counts.items())]
        if failures: self.cut_color_legend+=['NO REPRESENTADOS:']+failures
        self.cut_color_status.text='%d/%d cuerpos coloreados. %d vinculados; %d provisionales; %d sin representar.'%(sum(counts.values()),len(records),verified_count,provisional_count,len(failures))
        if conflicts: self.cut_color_status.text+=' %d familias visuales con referencias LDH distintas.'%conflicts
        if provisional_count or payload_error or getattr(self,'_cut_color_provisional',False): self.cut_color_status.text+=' Confirmar materiales y extremos.'
        self.app.activeViewport.refresh()

    def new_graphics(self):
        if self.graphics_closed: raise RuntimeError('Revision cerrada.')
        group=self.graphics_root.customGraphicsGroups.add()
        if group is None: raise RuntimeError('Fusion no creo el grafico de revision.')
        self.graphics=group
        self.graphics_pending.append(group)
        group.id=_REVIEW_GRAPHICS_ID
        group.isSelectable=False

    def clear_graphics(self):
        # Release only after successful deletion, otherwise retain for retry.
        self.graphics=None
        self.graphics_pending=[g for g in self.graphics_pending if not review_delete_graphics(g,self.app)]
        review_clear_root(self.graphics_root,self.app)
        try: self.app.activeViewport.refresh()
        except Exception: pass

    def close_graphics(self):
        self.graphics_closed=True
        self.clear_graphics()
        if self in _review_sessions and not self.graphics_pending:
            _review_sessions.remove(self)

    def highlight(self,segments,red=False,all_groups=None):
        if self.graphics_closed or self.graphics_busy: return
        self.graphics_busy=True
        try: self._highlight(segments,red,all_groups)
        finally:
            self.graphics_busy=False
            if self.graphics_closed: self.clear_graphics()

    def _highlight(self,segments,red=False,all_groups=None):
        self.clear_graphics()
        if self.graphics_closed: return
        self.new_graphics()
        groups=all_groups if all_groups is not None else [(segments,(230,40,40,255) if red else (255,135,0,255))]
        for segs,color in groups:
            if not segs: continue
            points=[v/10 for seg in segs for p in seg for v in p]
            coords=adsk.fusion.CustomGraphicsCoordinates.create(points)
            lines=self.graphics.addLines(coords,list(range(len(points)//3)),False)
            lines.color=adsk.fusion.CustomGraphicsShowThroughColorEffect.create(adsk.core.Color.create(*color),0.15)
            lines.weight=8
            lines.depthPriority=10
        self.app.activeViewport.refresh()
    def show_detail(self,entry):
        idx,label,total,records=entry
        lines=[label+' | LDHconnect '+VERSION,'Total geometrico: '+number_text(total)+' mm']
        try:
            edited=Decimal(self.rows[int(idx)][1].value.replace(',','.'))
            if edited.is_finite() and abs(edited-Decimal(str(total)))>Decimal('0.005'):
                lines.append('Total editado: '+format(edited,'f')+' mm (no modifica el resaltado)')
        except Exception: pass
        last=None; accounted=0
        for (name,kind,length),qty in row_breakdown(records):
            if name!=last: lines.append('\n'+name); last=name
            lines.append('%s: %s x %s mm = %s mm'%(kind,qty,number_text(length),number_text(length*qty)))
            accounted+=qty*length
        lines.append('\nSuma del detalle (redondeada): '+number_text(accounted)+' mm')
        lines.append('Las curvas se muestran por longitud desarrollada, no por segmentos de dibujo. En uniones, un tramo no equivale necesariamente a una pieza de corte original.')
        self.app.userInterface.messageBox('\n'.join(lines),'LDHconnect '+VERSION+' | Detalle')
    def export_diagnostic(self):
        ui=self.app.userInterface
        path=diagnostic_path(ui,self.app.activeDocument.name)
        if not path: return
        payload=diagnostic_payload(self)
        payload['joint_review_test']={'choices':['pending','straight_a_pass','straight_b_pass','mitre_orientation_pending','not_joint'],'candidates':self.joints,'geometry_recalculated':False}
        save_diagnostic(path,payload)
        ui.messageBox('Informe guardado. Adjunta este unico JSON en el chat. Incluye geometria visible y resultados; no modifica LDH.\n'+os.path.basename(path),'LDHconnect '+VERSION+' | Informe de pruebas')
    def show_legend(self):
        self.app.userInterface.messageBox('\n'.join(label+' : '+name+' (#%02X%02X%02X)'%rgb[:3] for _,label,name,rgb in self.legend)+'\nRojo: contornos pendientes (estimacion).','LDHconnect '+VERSION+' | Leyenda')
    def add_manual(self):
        self.manual_count+=1
        exact,options=choices_for(self.cat)
        self.add_row(self.manual_inputs,'Manual '+str(self.manual_count),0,exact,options)
        idx=str(len(self.rows)-1)
        self.row_groups[idx].isExpanded=True
    def add_row(self,inputs,label,total,exact,options,info_override=None,prefabricated=None,habitual_key=None):
        self.row_labels[str(len(self.rows))]=label
        if total:
            unit='ud' if prefabricated else 'mm'
            label=f'{label} · {review_number(total)} {unit}'
        idx=str(len(self.rows)); group=inputs.addGroupCommandInput('group_'+idx,label); ch=group.children
        group.isExpanded=False
        info=('Sin coincidencia exacta' if not exact and total else '%s coincidencias exactas'%len(exact) if total else 'Correccion manual opcional')
        if info_override:
            info=info_override+' | '+info
        if prefabricated:
            self.prefabricated_rows[idx]=prefabricated
            info='Espesor: '+number_text(prefabricated['thickness_mm'])+' mm. Elige la ficha o deja Sin vincular / omitir. No es necesario cambiar las unidades.'
            if not options: info+=' No hay fichas vigentes de prefabricados por unidades.'
        ch.addTextBoxCommandInput('info_'+idx,'Estado',info,2 if info_override or habitual_key else 1,True)
        dd=ch.addDropDownCommandInput('mat_'+idx,'Material LDH',adsk.core.DropDownStyles.TextListDropDownStyle)
        dd.listItems.add('Sin vincular / omitir',True)
        for m in options:
            name=catalog_option_label(m)
            if m in exact: name='[Exacto] '+name
            dd.listItems.add(name,False)
        if not prefabricated: dd.listItems.add('Introducir denominacion manual...',False)
        manual=ch.addStringValueInput('manual_name_'+idx,'Denominacion en Stock','')
        manual.isVisible=False
        self.manual_names[idx]=manual
        self.row_groups[idx]=group
        mm=ch.addStringValueInput('mm_'+idx,'Unidades' if prefabricated else 'Total mm',number_text(total))
        self.rows.append((dd,mm,options,total))
        eligible=options if prefabricated else exact
        if habitual_key and eligible:
            previous=read_habitual(habitual_key)
            saved=saved_material_index(options,previous)
            if saved:
                status=ch.itemById('info_'+idx)
                status.text=info+'\nHabitual: '+options[saved-1]['name']
            mode=ch.addDropDownCommandInput('habitual_'+idx,'Recordar vínculo',adsk.core.DropDownStyles.TextListDropDownStyle)
            mode.listItems.add('Recordar el primer vínculo',True)
            mode.listItems.add('Solo este trabajo',False)
            mode.listItems.add('Usar como habitual',False)
            self.habitual_rows[idx]=(habitual_key,mode,eligible)
    def refresh_overview(self):
        counts=Counter()
        omissions=[]
        for i,(dd,quantity,options,total) in enumerate(self.rows):
            idx=str(i)
            unit='ud' if idx in self.prefabricated_rows else 'mm'
            label=self.row_labels.get(idx,'Fila '+str(i+1))
            try: value=Decimal(quantity.value.strip().replace(',','.'))
            except InvalidOperation: value=Decimal('NaN')
            if not value.is_finite() or value<0 or (unit=='ud' and value not in (0,1)):
                counts['por revisar']+=1
                continue
            try:
                alternate,_=self.split_values(idx)
                if alternate and (alternate>value+Decimal('0.05') or abs(value-Decimal(str(total)))>Decimal('0.005')):
                    raise ValueError('Reparto no válido.')
            except ValueError:
                counts['por revisar']+=1
                continue
            if value==0:
                if total:
                    counts['omisiones']+=1
                    omissions.append(label+' · '+number_text(total)+' '+unit)
                continue
            index=dd.selectedItem.index
            linked=0<index<=len(options)
            manual=index==len(options)+1 and bool(self.manual_names[idx].value.strip())
            if linked or manual or (alternate and alternate>=value-Decimal('0.05')):
                counts['con material']+=1
            elif index!=0:
                counts['por revisar']+=1
            if index==0 and value-alternate>0 and (not alternate or value-alternate>Decimal('0.05')):
                counts['omisiones']+=1
                omissions.append(label+' · '+number_text(value-alternate)+' '+unit)
                if alternate: counts['con material']+=1
        status=' · '.join(f'{counts[label]} {label}' for label in ('con material','omisiones','por revisar') if counts[label])
        self.overview.formattedText='<b>Despiece de materiales · LDHconnect '+VERSION+'</b><br />'+(status or 'Sin materiales lineales ni prefabricados por enviar.')
        self.omission_status.isVisible=bool(omissions)
        self.omission_status.text=('NO SE ENVIARÁN A LA RECETA (se conservan las medidas y el diseño):\n'+'\n'.join(omissions)+'\nRevisa y confirma las omisiones antes de enviar.') if omissions else ''
    def assignment_key(self,idx):
        import hashlib
        if idx in self.prefabricated_rows:
            item={k:v for k,v in self.prefabricated_rows[idx].items() if k!='shape_signature'}
            return hashlib.sha256(json.dumps(item,sort_keys=True).encode()).hexdigest()
        detail=self.detail_rows.get('detail_'+idx)
        if not detail: return None
        segments=self.highlight_rows.get('highlight_'+idx,([],None))[0]
        signature=[detail[1],round(detail[2],4),detail[3],segments]
        return hashlib.sha256(json.dumps(signature,sort_keys=True).encode()).hexdigest()
    def selection_record(self,dd,options,manual):
        i=dd.selectedItem.index
        return {'manual':manual.value} if i==len(options)+1 else {'id':options[i-1]['id'],'catalog_key':list(catalog_key(options[i-1]))} if i else {'omit':True}
    def restore_selection(self,dd,options,manual,record):
        if record.get('omit') is True:
            dd.listItems.item(0).isSelected=True; manual.isVisible=False
            return True
        if 'manual' in record:
            dd.listItems.item(len(options)+1).isSelected=True; manual.value=record['manual']; manual.isVisible=True
            return True
        index=saved_material_index(options,record)
        if index: dd.listItems.item(index).isSelected=True
        return bool(index)
    def restore_assignments(self):
        saved={}
        try:
            design=adsk.fusion.Design.cast(self.app.activeProduct)
            attr=design.rootComponent.attributes.itemByName('LDHconnect','material_assignments_v22')
            if attr:
                data=json.loads(attr.value)
                if isinstance(data,dict): saved=data
        except Exception: pass
        for i,(dd,mm,options,total) in enumerate(self.rows):
            idx=str(i)
            record=saved.get(self.assignment_key(idx),{})
            manual=self.manual_names[idx]
            restored=self.restore_selection(dd,options,manual,record.get('main',{}))
            if not restored and idx in self.habitual_rows and not record.get('split'):
                key,_,_=self.habitual_rows[idx]
                restored=self.restore_selection(dd,options,manual,read_habitual(key))
                # J41: a unique, exact round-stock match needs no remembered link.
                # Never override an explicit saved selection or an ambiguous diameter.
                _,_,eligible=self.habitual_rows[idx]
                if (not restored and not record.get('main') and not manual.isVisible
                        and key and key[0]=='round' and len(eligible)==1
                        and eligible[0] in options and matching(eligible[0],'round',key[1])):
                    dd.listItems.item(options.index(eligible[0])+1).isSelected=True
            if record.get('split'):
                self.toggle_split(idx); e=self.split_rows[idx]
                self.restore_selection(e['dd'],options,e['manual'],record.get('alternative',{}))
                for j,(ctl,length) in enumerate(e['checks']): ctl.value=j in record['split']
                self.update_split(idx)

    def remember_materials(self):
        candidates=defaultdict(list)
        for idx,(key,mode,eligible) in self.habitual_rows.items():
            action=mode.selectedItem.index
            if action==1: continue
            dd,mm,options,_=self.rows[int(idx)]
            choice=dd.selectedItem.index
            if not 0<choice<=len(options): continue
            material=options[choice-1]
            if material not in eligible: continue
            amount,_=self.split_values(idx)
            if Decimal(mm.value.replace(',','.'))-amount<=Decimal('0.005'): continue
            candidates[habitual_path(key)].append((key,action,material,options))
        for records in candidates.values():
            explicit=[record for record in records if record[1]==2]
            key,_,material,options=(explicit or records)[0]
            # Two unlike parts in the same design must not teach conflicting
            # defaults. A single explicit choice can resolve them.
            if any(record[2]['id']!=material['id'] for record in (explicit or records)): continue
            if explicit or not saved_material_index(options,read_habitual(key)):
                write_habitual(key,material)
    def save_assignments(self):
        design=adsk.fusion.Design.cast(self.app.activeProduct)
        attr=design.rootComponent.attributes.itemByName('LDHconnect','material_assignments_v22')
        saved=json.loads(attr.value) if attr else {}
        if not isinstance(saved,dict):raise ValueError('Asignaciones existentes no válidas.')
        for i,(dd,mm,options,total) in enumerate(self.rows):
            idx=str(i); key=self.assignment_key(idx)
            if not key: continue
            record={'main':self.selection_record(dd,options,self.manual_names[idx])}
            e=self.split_rows.get(idx)
            if e:
                record['split']=[j for j,(ctl,length) in enumerate(e['checks']) if ctl.value]
                record['alternative']=self.selection_record(e['dd'],options,e['manual'])
            saved[key]=record
        design.rootComponent.attributes.add('LDHconnect','material_assignments_v22',json.dumps(saved,ensure_ascii=False))
    def selected_material(self, idx):
        dd,mm,options,total=self.rows[int(idx)]
        choice=dd.selectedItem.index
        if choice==0: return None
        if choice==len(options)+1: return resolve_manual_material(self.manual_names[str(idx)].value,self.cat)
        return options[choice-1]
    def toggle_split(self,idx):
        if idx in self.split_rows:
            self.split_rows[idx]['group'].isExpanded=True
            return
        detail=self.detail_rows['detail_'+idx]; records=detail[3]
        group=self.row_groups[idx].children.addGroupCommandInput('split_group_'+idx,'Tramos para material alternativo')
        group.isExpanded=True; ch=group.children
        checks=[]
        for name,kind,length,qty in records:
            for k in range(int(qty)):
                ctl=ch.addBoolValueInput('split_check_'+idx+'_'+str(len(checks)),name+' | '+number_text(length)+' mm',True,'',False)
                checks.append((ctl,Decimal(str(length))))
        options=self.rows[int(idx)][2]
        dd=ch.addDropDownCommandInput('split_mat_'+idx,'Material alternativo',adsk.core.DropDownStyles.TextListDropDownStyle)
        dd.listItems.add('Seleccionar...',True)
        for m in options: dd.listItems.add(catalog_option_label(m),False)
        dd.listItems.add('Introducir denominacion manual...',False)
        manual=ch.addStringValueInput('split_name_'+idx,'Denominacion en Stock',''); manual.isVisible=False
        summary=ch.addTextBoxCommandInput('split_total_'+idx,'Reparto','0 mm alternativo',2,True)
        self.split_rows[idx]={'group':group,'checks':checks,'dd':dd,'manual':manual,'summary':summary}
    def split_values(self,idx):
        entry=self.split_rows.get(idx)
        if not entry: return Decimal(0),None
        amount=sum((length for ctl,length in entry['checks'] if ctl.value),Decimal(0))
        if not amount: return amount,None
        choice=entry['dd'].selectedItem.index; options=self.rows[int(idx)][2]
        if choice==0: raise ValueError('Selecciona el material alternativo.')
        material=resolve_manual_material(entry['manual'].value,self.cat) if choice==len(options)+1 else options[choice-1]
        return amount,material
    def update_split(self,idx):
        entry=self.split_rows[idx]; options=self.rows[int(idx)][2]
        entry['manual'].isVisible=entry['dd'].selectedItem.index==len(options)+1
        amount=sum((length for ctl,length in entry['checks'] if ctl.value),Decimal(0))
        total=Decimal(str(self.rows[int(idx)][3]))
        entry['summary'].text=number_text(max(0,total-amount))+' mm principal | '+number_text(amount)+' mm alternativo'
    def manufacturing_descriptors(self):
        # Read-only, per review. Never change the existing length calculation.
        if hasattr(self, '_manufacturing_descriptors'):
            return self._manufacturing_descriptors
        counts=Counter()
        for detail in self.detail_rows.values():
            for name,kind,length,qty in detail[3]: counts[name]+=qty
        by_name=defaultdict(list)
        for body,entry in self.diagnostic_bodies:
            by_name[entry['body']].append((body,entry))
        result={}
        for name,items in by_name.items():
            # Never attribute a whole-body envelope to a member of a fused solid.
            if counts[name]!=1 or len(items)!=1: continue
            body,entry=items[0]
            if entry.get('mode') not in ('simple','complex','independent_rectangular_stock'): continue
            try:
                if not body.isSolid or body.isSheetMetal or body.lumps.count!=1: continue
                if entry.get('errors') or entry.get('face_errors') or entry.get('special_piece'): continue
                descriptor=saw_stock_descriptor(body)
                if descriptor: result[name]=descriptor
                else:
                    candidates=short_stock_descriptors(body)
                    if candidates: result[name]=candidates
            except Exception:
                # No end-angle claim when geometric verification fails.
                continue
        self._manufacturing_descriptors=result
        return result

    def export_payload(self, include_geometry=True):
        if self.compound_enabled is not None and self.compound_enabled.value:
            return self.compound_payload(include_geometry)
        return self.payload(include_geometry=include_geometry)

    def compound_payload(self, include_geometry=True):
        if not self.confirm.value: raise ValueError('Confirma que has revisado las medidas y las omisiones.')
        if not self.name.value.strip(): raise ValueError('Indica el nombre general del concepto.')
        models=compound_origin_models(self.diagnostic_bodies)
        if len(models)<2 or set(models)!=set(self.compound_models): raise ValueError('Los modelos han cambiado. Reabre Despiece MM.')
        owner={entry['body']:oid for oid,model in models.items() for _,entry in model['bodies']}
        buckets={oid:{'rows':[],'cuts':[],'units':[],'seen':set()} for oid in models}
        def assign(material,record):
            name,kind,length=record
            if name not in owner: raise ValueError('Tramo sin modelo de origen: '+name)
            b=buckets[owner[name]]; b['rows'].append((material,length,1)); b['cuts'].append((material,name,kind,length)); b['seen'].add(name)
        for i,(dd,mm,options,total) in enumerate(self.rows):
            idx=str(i); value=Decimal(mm.value.replace(',','.'))
            if not value.is_finite() or value<0: raise ValueError('Cantidad no valida.')
            if idx in self.prefabricated_rows:
                name=self.prefabricated_rows[idx]['body']; material=self.selected_material(idx) if value else None
                if value not in (0,1) or name not in owner: raise ValueError('Prefabricado sin cantidad o procedencia válida: '+name)
                b=buckets[owner[name]]
                if material is not None:b['units'].append((material,1))
                b['seen'].add(name); continue
            detail=self.detail_rows.get('detail_'+idx); records=detail[3] if detail else []
            if not records or abs(value-Decimal(str(total)))>Decimal('0.005') or abs(sum((Decimal(str(l))*q for _,_,l,q in records),Decimal(0))-value)>Decimal('0.005'):
                raise ValueError('Envio compuesto: conserva el total geométrico de cada fila. Para omitir, deja Sin vincular / omitir. Restablece la fila '+str(i+1)+'.')
            expanded=[(n,k,l) for n,k,l,q in records for _ in range(int(q))]
            amount,alt=self.split_values(idx); entry=self.split_rows.get(idx)
            flags=[bool(ctl.value) for ctl,l in entry['checks']] if entry else [False]*len(expanded)
            if len(flags)!=len(expanded): raise ValueError('Tramos alternativos no verificables.')
            main=self.selected_material(idx) if not all(flags) else None
            for flag,record in zip(flags,expanded):
                material=alt if flag else main
                if material is None:
                    name=record[0]
                    if name not in owner:raise ValueError('Tramo omitido sin modelo de origen: '+name)
                    buckets[owner[name]]['seen'].add(name)
                else:assign(material,record)
        parts=[]; descriptors=self.manufacturing_descriptors() if include_geometry else {}
        for oid,model in models.items():
            b=buckets[oid]; missing={entry['body'] for _,entry in model['bodies']}-b['seen']
            if missing: raise ValueError('Modelo '+model['name']+': piezas sin material/despiece: '+', '.join(sorted(missing)[:8]))
            # Never silently export a body with residual unresolved geometry.
            if any(entry.get('special_piece') or entry.get('errors') or entry.get('face_errors') for _,entry in model['bodies']):
                raise ValueError('Modelo '+model['name']+': geometria pendiente de revisar.')
            recipe=concept_payload(model['name'],b['rows'],b['units'],[(m,l,1) for m,n,k,l in b['cuts']])['concepts'][0]
            if recipe.get('ldhPendingStockMaterials'): raise ValueError('Vincula materiales de Stock antes del envio compuesto: '+model['name'])
            recipe['fusionCatalogV1']=True
            recipe['fusionOriginIdV1']=oid
            if include_geometry:
                locations={}; cuts=recipe.get('cutsV1',{})
                verified=manufacturing_geometry(b['cuts'],descriptors,cuts,locations)
                if verified: recipe['cutGeometryV1']=verified
                try:
                    positional=assembly_length_locations(b['cuts'],model['bodies'],cuts,verified,locations)
                    preview=assembly_preview(model['bodies'],locations,verified,positional)
                    if preview: recipe['assemblyPreviewV1']=preview
                except Exception: pass
            parts.append({'id':'vp_'+oid,'name':model['name'],'recipe':recipe})
        return {'format':'ldh_concepts_v2','fusionCompoundV1':True,'fusionCatalogV1':True,'concepts':[],'variableConceptsV1':[{'name':self.name.value.strip(),'type':'compound','parts':parts}]}

    def payload(self, include_geometry=True, require_confirm=True):
        if require_confirm and not self.confirm.value: raise ValueError('Confirma que has revisado las medidas y las omisiones.')
        rows=[]
        cut_rows=[]
        geometry_rows=[]
        incomplete=set()
        prefabricated=[]
        if not require_confirm: self._cut_color_provisional=False
        for i,(dd,mm,options,total) in enumerate(self.rows):
            value=Decimal(mm.value.replace(',','.'))
            if str(i) in self.prefabricated_rows:
                if not value.is_finite() or value not in (0,1): raise ValueError('La cantidad del prefabricado debe ser 0 o 1.')
                if value:
                    material=self.selected_material(str(i))
                    if material is not None:prefabricated.append((material,1))
                continue
            if not value.is_finite() or value<0: raise ValueError('Longitud total no valida.')
            idx=str(i)
            detail=self.detail_rows.get('detail_'+idx)
            records=detail[3] if detail else []
            verified=bool(records) and abs(value-Decimal(str(total)))<=Decimal('0.005') and abs(sum((Decimal(str(l))*q for _,_,l,q in records),Decimal(0))-value)<=Decimal('0.005')
            amount,alt=self.split_values(idx)
            entry=self.split_rows.get(idx)
            expanded=[(n,k,l) for n,k,l,q in records for _ in range(int(q))] if include_geometry and verified else []
            if amount:
                if abs(value-Decimal(str(total)))>Decimal('0.005'): raise ValueError('Restablece el total geometrico antes de separar tramos.')
                if amount>value+Decimal('0.05'): raise ValueError('Los tramos superan el total.')
                if abs(amount-value)<=Decimal('0.05'): amount=value
                rows.append((alt,amount,1))
                if verified and entry:
                    cut_rows.extend((alt,l,1) for ctl,l in entry['checks'] if ctl.value)
                    if expanded: geometry_rows.extend((alt,*record) for (ctl,_),record in zip(entry['checks'],expanded) if ctl.value)
                else: incomplete.add(alt['name'])
                value-=amount
            if value==0: continue
            material=self.selected_material(str(i))
            if material is None and not require_confirm:
                # Unique exact catalog candidate: only for visual preview.
                eligible=self.habitual_rows.get(idx,(None,None,[]))[2]
                self._cut_color_provisional=True
                if len(eligible)==1: material=eligible[0]
                else: continue
            if material is None:
                # Explicitly unlinked rows are excluded without zeroing detected lengths.
                continue
            rows.append((material,value,1))
            if verified:
                if entry:
                    cut_rows.extend((material,l,1) for ctl,l in entry['checks'] if not ctl.value)
                    if expanded: geometry_rows.extend((material,*record) for (ctl,_),record in zip(entry['checks'],expanded) if not ctl.value)
                else:
                    cut_rows.extend((material,l,q) for _,_,l,q in records)
                    geometry_rows.extend((material,*record) for record in expanded)
            else: incomplete.add(material['name'])
        payload=concept_payload(self.name.value,rows,prefabricated,[r for r in cut_rows if r[0]['name'] not in incomplete])
        if include_geometry:
            concept=payload['concepts'][0]
            locations={}
            verified=manufacturing_geometry(geometry_rows,self.manufacturing_descriptors(),concept.get('cutsV1',{}),locations)
            if verified: concept['cutGeometryV1']=verified
            self._cut_color_locations=dict(locations)
            try:
                cuts=concept.get('cutsV1',{})
                positional=assembly_length_locations(geometry_rows,self.diagnostic_bodies,cuts,verified,locations)
                preview=assembly_preview(self.diagnostic_bodies,locations,verified,positional)
                if preview: concept['assemblyPreviewV1']=preview
            except Exception:
                # Optional drawing metadata must never block the purchasing export.
                pass
        return payload

class ReviewChanged(adsk.core.InputChangedEventHandler):
    def __init__(self,review): super().__init__(); self.review=review
    def notify(self,args):
        if self.review.graphics_closed or self.review.graphics_busy: return
        try:
            if args.input.id=='cut_color_enabled':
                if args.input.value: self.review.refresh_cut_colors()
                else: self.review.clear_graphics()
            elif args.input.id=='cut_color_refresh':
                self.review.cut_color_enabled.value=True
                self.review.refresh_cut_colors()
            elif args.input.id=='cut_color_restore':
                self.review.cut_color_enabled.value=False
                self.review.clear_graphics()
                self.review.cut_color_status.text='Colores originales.'
            elif args.input.id=='cut_color_legend':
                self.review.app.userInterface.messageBox('\n'.join(self.review.cut_color_legend) or 'No hay grupos visibles.','Grupos de corte LDH')
            elif args.input.id.startswith('joint_'):
                self.review.joint_changed(args.input.id)
            elif args.input.id=='save_concept_json':
                deliver_review(self.review,export_json=True)
            elif args.input.id=='common_pilot_send':
                deliver_common_pilot(self.review)
            elif args.input.id=='export_diag_top':
                self.review.export_diagnostic()
            elif args.input.id in self.review.highlight_rows:
                segments,color=self.review.highlight_rows[args.input.id]
                self.review.highlight([],all_groups=[(segments,color)])
            elif args.input.id=='show_all':
                self.review.highlight([],all_groups=list(self.review.highlight_rows.values()))
            elif args.input.id in self.review.detail_rows:
                self.review.show_detail(self.review.detail_rows[args.input.id])
            elif args.input.id=='show_legend':
                self.review.show_legend()
            elif args.input.id=='show_special':
                self.review.highlight(self.review.visual.get('special',[]),True)
            elif args.input.id=='show_pending':
                pending=self.review.visual.get('pending',[])
                if pending: self.review.highlight(pending,True)
                else: self.review.app.userInterface.messageBox('No hay contornos residuales disponibles. Consulta el diagnostico; no implica despiece completo.')
            elif args.input.id=='export_diag':
                self.review.export_diagnostic()
            elif args.input.id=='show_diag':
                self.review.app.userInterface.messageBox(self.review.report,'LDHconnect '+VERSION+' | Diagnostico')
            elif args.input.id=='add_manual':
                self.review.add_manual()
                self.review.confirm.value=False
            elif args.input.id.startswith('split_'):
                parts=args.input.id.split('_')
                if len(parts)==2: self.review.toggle_split(parts[1])
                elif parts[1] in ('check','mat','name'): self.review.update_split(parts[2])
                self.review.refresh_overview()
                self.review.confirm.value=False
            elif args.input.id.startswith('mat_'):
                idx=args.input.id.split('_')[1]
                self.review.manual_names[idx].isVisible=args.input.selectedItem.index==len(self.review.rows[int(idx)][2])+1
                self.review.refresh_overview()
                self.review.confirm.value=False
            elif args.input.id.startswith(('manual_name_','mm_')):
                self.review.refresh_overview()
                self.review.confirm.value=False
            elif args.input.id=='compound_export':
                self.review.compound_model_group.isVisible=bool(args.input.value)
                self.review.confirm.value=False
            elif args.input.id=='concept_name':
                self.review.confirm.value=False
            if args.input.id.startswith(('mat_','manual_name_','mm_','split_')) and getattr(self.review,'cut_color_enabled',None) and self.review.cut_color_enabled.value:
                self.review.refresh_cut_colors()
        except Exception: _ui.messageBox(traceback.format_exc(),'LDHconnect '+VERSION)

class DestroyReview(adsk.core.CommandEventHandler):
    def __init__(self,review): super().__init__(); self.review=review
    def notify(self,args):
        try: self.review.close_graphics()
        except Exception as exc: self.review.app.log('LDH Despiece: cierre de revision: '+str(exc))

class ValidateReview(adsk.core.ValidateInputsEventHandler):
    def __init__(self,review): super().__init__(); self.review=review
    def notify(self,args):
        if self.review.common_busy:
            args.areInputsValid=False;return
        try: self.review.export_payload(include_geometry=False); args.areInputsValid=True
        except Exception: args.areInputsValid=False

def save_review_links(review):
    warnings=[]
    try:
        review.save_assignments()
    except Exception:
        warnings.append('Fusion no pudo guardar las asignaciones en el diseño.')
    try:
        review.remember_materials()
    except Exception:
        warnings.append('No se pudieron guardar los materiales habituales en este equipo.')
    return warnings

def open_fusion_draft(payload):
    """Use the existing LDH fragment receiver without Windows shell URL limits."""
    import zlib, tempfile
    raw=json.dumps(payload,ensure_ascii=False,separators=(',',':')).encode('utf-8')
    if len(raw)>1000000:
        raise ValueError('El borrador supera el limite de recepcion directa de LDH. Usa Guardar copia JSON; no se ha omitido ningun dato.')
    fragment='z64:'+base64.urlsafe_b64encode(zlib.compress(raw,9)).decode('ascii').rstrip('=')
    url=CONFIGURATION_URL+'#ldh-fusion='+fragment
    if len(url)<=1800:
        return webbrowser.open(url,new=2)
    # Windows launches only a short local file URI. Chrome/Edge then navigate
    # internally to the full HTTPS fragment; fragments are not sent to servers.
    folder=Path(tempfile.gettempdir())/'LDHconnect-transfer'
    folder.mkdir(exist_ok=True)
    for old in folder.glob('ldh-draft-*.html'):
        try:
            if time.time()-old.stat().st_mtime>1200: old.unlink()
        except OSError: pass
    html=('<!doctype html><html lang="es"><meta charset="utf-8">'
          '<meta name="referrer" content="no-referrer"><title>LDHconnect</title>'
          '<body><p>Abriendo el borrador en Configuracion LDH...</p>'
          '<p><a rel="noreferrer" href="'+escape(url,quote=True)+'">Abrir LDH si no se abre automaticamente</a></p>'
          '<script>location.replace('+json.dumps(url)+');</script></body></html>')
    with tempfile.NamedTemporaryFile(mode='w',encoding='utf-8',suffix='.html',prefix='ldh-draft-',dir=str(folder),delete=False) as f:
        f.write(html); path=Path(f.name)
    if not webbrowser.open(path.as_uri(),new=2):
        try: path.unlink()
        except OSError: pass
        return False
    return True


def deliver_review(review,export_json=False):
    ui=review.app.userInterface
    title='LDHconnect '+VERSION
    try:
        payload=review.export_payload()
    except ValueError as exc:
        ui.messageBox(str(exc),title)
        return
    compound=bool(payload.get('fusionCompoundV1'))
    if not export_json:
        if not compound:
            concept=payload['concepts'][0]
            missing=[line.split('=',1)[0] for line in concept['lines'] if line.split('=',1)[0] not in concept.get('cutsV1',{})]
            if missing:
                ui.messageBox('Sin despiece individual verificable (LDH solo recibira el total): '+', '.join(missing),title)
        try:
            opened=open_fusion_draft(payload)
        except ValueError as exc:
            ui.messageBox(str(exc),title); return
        if not opened:
            ui.messageBox('Fusion no pudo abrir el navegador. Usa Guardar copia JSON como alternativa.',title)
            return
        warnings=save_review_links(review)
        if warnings: ui.messageBox('\n'.join(warnings),title)
        return

    dialog=ui.createFileDialog()
    dialog.title='Guardar concepto variable compuesto LDH' if compound else 'Guardar concepto LDH'
    dialog.filter='JSON (*.json)'
    dialog.initialFilename='concepto_variable_compuesto_LDH.json' if compound else 'concepto_LDH.json'
    if dialog.showSave()!=adsk.core.DialogResults.DialogOK: return
    path=dialog.filename
    if not path.lower().endswith('.json'): path+='.json'
    with open(path,'w',encoding='utf-8') as f: json.dump(payload,f,ensure_ascii=False,indent=2)
    warnings=save_review_links(review)
    extra='\n'+'\n'.join(warnings) if warnings else '\nGuarda el diseno de Fusion para conservar sus asignaciones.'
    pending=[] if compound else payload['concepts'][0].get('ldhPendingStockMaterials',[])
    if pending: extra+='\nPendientes de alta/vinculacion en Stock: '+', '.join(pending)
    ui.messageBox('Concepto JSON preparado. En Configuracion, selecciona Importar borrador de Fusion.'+extra,title)



# Embedded, generated from almacenamiento-comun/transferencia; keep local scope.
def _build_common_pilot_runtime():
    """Local-only, provider-independent Configuracion draft transport (R1 pilot).
    No Fusion imports, browser launch, cloud writes or publication.
    """
    from hashlib import sha256
    from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
    from pathlib import Path
    from threading import Event, Lock, Thread, Timer
    from time import monotonic
    from urllib.parse import urlsplit
    import json
    import re
    import struct
    import uuid

    SCHEMA = 'ldh-config-assets-1'
    MAX_RECIPE = 1_000_000
    MAX_PDF = 12 * 1024**2
    MAX_PLANS = 12
    MAX_PLAN_TOTAL = 40 * 1024**2
    MAX_GLB = 75 * 1024**2
    MAX_TOTAL = 100_000_000
    JSON = 'application/json'
    PDF = 'application/pdf'
    GLB = 'model/gltf-binary'


    def _name(value, limit):
        if not isinstance(value, str) or not value.strip() or len(value) > limit or any(ord(c) < 32 for c in value):
            raise ValueError('Nombre no válido')
        return value


    def _revision(value):
        if type(value) is not int or not 1 <= value <= 2**53-1:
            raise ValueError('Revisión no válida')
        return value


    def _read(path, limit):
        with Path(path).open('rb') as stream:
            raw = stream.read(limit+1)
        if not raw or len(raw) > limit:
            raise ValueError('Archivo vacío o superior al límite')
        return raw


    def build_bundle(recipe, plans=(), model=None, *, source=None):
        """plans: iterable (metadata from planos.linked_plan_files, Path).
        model: optional GLB Path. Source is optional for unsaved models without plans.
        Bytes are an immutable local snapshot; no caller file is changed.
        """
        if not isinstance(recipe, dict) or recipe.get('format') != 'ldh_concepts_v2':
            raise ValueError('Formato de receta no válido')
        raw_recipe = json.dumps(recipe, ensure_ascii=False, allow_nan=False, separators=(',', ':')).encode('utf-8')
        if len(raw_recipe) > MAX_RECIPE:
            raise ValueError('Receta superior a 1 MB')
        if source is not None:
            source = {'id': _name(source['id'], 512), 'revision': _revision(source['revision'])}
        plans = list(plans)
        if len(plans) > MAX_PLANS or (plans and source is None):
            raise ValueError('Demasiados planos o diseño sin identificar')
        assets = {}
        total = 0

        def add(raw, mime):
            nonlocal total
            key = sha256(raw).hexdigest()
            if key not in assets:
                if total + len(raw) > MAX_TOTAL:
                    raise ValueError('Paquete superior a 100 MB')
                assets[key] = (raw, mime)
                total += len(raw)
            elif assets[key] != (raw, mime):
                raise ValueError('Conflicto de contenido')
            return {'sha256': key, 'size': len(raw), 'mime': mime}

        manifest = {'schema': SCHEMA, 'source': source, 'recipe': add(raw_recipe, JSON), 'plans': [], 'model': None}
        seen = set()
        plan_total = 0
        for order, (row, path) in enumerate(plans):
            key = row['id']
            if not isinstance(key, str) or not re.fullmatch('[a-f0-9]{32}', key) or key in seen:
                raise ValueError('Identidad del plano no válida o repetida')
            seen.add(key)
            raw = _read(path, MAX_PDF)
            if not raw.startswith(b'%PDF-') or len(raw) != row['size'] or len(raw) < 6:
                raise ValueError('PDF incompleto o no válido')
            plan_total += len(raw)
            if plan_total > MAX_PLAN_TOTAL:
                raise ValueError('Planos superiores a 40 MiB')
            manifest['plans'].append({'id': key, 'name': _name(row['name'], 160), 'revision': _revision(row['revision']), 'order': order, 'asset': add(raw, PDF)})
        if model is not None:
            path = Path(model)
            raw = _read(path, MAX_GLB)
            if len(raw) < 20 or struct.unpack_from('<4sII', raw) != (b'glTF', 2, len(raw)):
                raise ValueError('GLB incompleto o no válido')
            manifest['model'] = {'name': _name(path.stem, 120), 'asset': add(raw, GLB)}
        return manifest, assets


    class LocalTransfer:
        """A short-lived, read-only loopback server. This pilot only accepts a local UI origin."""
        def __init__(self, bundle, origin, ttl=600):
            parsed = urlsplit(origin)
            if (parsed.scheme != 'http' or parsed.hostname != '127.0.0.1' or parsed.port is None or
                    origin != f'http://127.0.0.1:{parsed.port}' or not 1 <= ttl <= 600):
                raise ValueError('El piloto exige un origen local y caducidad máxima de 10 minutos')
            manifest, assets = bundle
            self.nonce = uuid.uuid4().hex
            self.expires = monotonic() + ttl
            self.lock = Lock()
            self.closed = False
            self.received = Event()
            prefix = '/' + self.nonce + '/'
            routes = {'manifest': (json.dumps(manifest, ensure_ascii=False, separators=(',', ':')).encode(), JSON)}
            routes.update({'asset/' + key: value for key, value in assets.items()})
            self.routes = routes
            owner = self

            class Receiver(BaseHTTPRequestHandler):
                def log_message(self, *_):
                    pass

                def allowed(self):
                    return not (owner.closed or owner.received.is_set() or monotonic() >= owner.expires or self.headers.get('Origin') != origin or
                            self.headers.get('Host') != f'127.0.0.1:{self.server.server_port}' or not self.path.startswith(prefix))

                def route(self):
                    return routes.get(self.path[len(prefix):]) if self.allowed() else None

                def reply(self, status, raw, mime):
                    self.send_response(status)
                    self.send_header('Access-Control-Allow-Origin', origin)
                    self.send_header('Access-Control-Allow-Methods', 'GET, POST, OPTIONS')
                    self.send_header('Access-Control-Allow-Private-Network', 'true')
                    self.send_header('Cache-Control', 'no-store')
                    self.send_header('Vary', 'Origin')
                    self.send_header('Content-Type', mime)
                    self.send_header('Content-Length', str(len(raw)))
                    self.end_headers()
                    if raw:
                        self.wfile.write(raw)

                def do_OPTIONS(self):
                    if not self.route() and not (self.allowed() and self.path == prefix + 'received'):
                        self.send_error(403)
                    else:
                        self.reply(204, b'', 'text/plain')

                def do_GET(self):
                    route = self.route()
                    if route is None:
                        self.send_error(403)
                        return
                    try:
                        self.reply(200, *route)
                    except (BrokenPipeError, ConnectionResetError):
                        pass

                def do_POST(self):
                    with owner.lock:
                        accepted = (self.allowed() and self.path == prefix + 'received' and
                                    self.headers.get('Content-Length', '0') == '0' and
                                    self.headers.get('Transfer-Encoding') is None)
                        if accepted:
                            owner.received.set()
                    if not accepted:
                        self.send_error(403)
                        return
                    try:
                        self.reply(204, b'', 'text/plain')
                    finally:
                        Thread(target=owner.close, daemon=True).start()

            self.server = ThreadingHTTPServer(('127.0.0.1', 0), Receiver)
            self.server.daemon_threads = True
            self.port = self.server.server_port
            self.thread = Thread(target=self.server.serve_forever, daemon=True)
            self.thread.start()
            self.timer = Timer(ttl, self.close)
            self.timer.daemon = True
            self.timer.start()

        def close(self):
            with self.lock:
                if self.closed:
                    return
                self.closed = True
            self.timer.cancel()
            self.server.shutdown()
            self.server.server_close()
            self.routes.clear()

    """Ephemeral static UI and separate transfer server; no cloud writes."""
    from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
    from pathlib import Path
    from threading import Lock, Thread, Timer
    import uuid

    RESOURCE_MIMES = {'pilot.html':'text/html; charset=utf-8','pilot.css':'text/css; charset=utf-8',
                      'pilot.mjs':'text/javascript; charset=utf-8','recipe-validation.mjs':'text/javascript; charset=utf-8',
                      'draft-receiver.mjs':'text/javascript; charset=utf-8'}

    def read_resources():
        import zlib, base64
        # LDH development commit 7f3aa5b: immutable, compressed local resources.
        packed = {'pilot.html': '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', 'pilot.css': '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', 'pilot.mjs': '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', 'draft-receiver.mjs': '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', 'recipe-validation.mjs': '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'}
        return {name:zlib.decompress(base64.b64decode(value)) for name,value in packed.items()}

    class PilotSession:
        def __init__(self, bundle, resources=None, ttl=600):
            self.lock=Lock()
            self.closed=False
            self.transfer=None
            self.timer=None
            resources=read_resources() if resources is None else resources
            if set(resources)!=set(RESOURCE_MIMES) or not 1<=ttl<=600:
                raise ValueError('Recursos o caducidad no válidos')
            prefix='/'+uuid.uuid4().hex+'/'
            owner=self
            class UI(BaseHTTPRequestHandler):
                def log_message(self,*_): pass
                def do_GET(self):
                    name=self.path[len(prefix):] if self.path.startswith(prefix) else ''
                    if (owner.closed or self.headers.get('Host')!=f'127.0.0.1:{self.server.server_port}' or name not in resources):
                        self.send_error(404);return
                    raw=resources[name]
                    self.send_response(200)
                    self.send_header('Content-Type',RESOURCE_MIMES[name])
                    self.send_header('Content-Length',str(len(raw)))
                    self.send_header('Cache-Control','no-store')
                    self.send_header('Referrer-Policy','no-referrer')
                    self.send_header('X-Content-Type-Options','nosniff')
                    self.send_header('Content-Security-Policy',"default-src 'none'; script-src 'self'; style-src 'self' 'unsafe-inline'; img-src data:; connect-src http://127.0.0.1:*; base-uri 'none'; frame-ancestors 'none'; form-action 'none'")
                    self.end_headers();self.wfile.write(raw)
            self.server=ThreadingHTTPServer(('127.0.0.1',0),UI)
            self.server.daemon_threads=True
            self.thread=Thread(target=self.server.serve_forever,daemon=True)
            self.thread.start()
            self.origin=f'http://127.0.0.1:{self.server.server_port}'
            try:
                self.transfer=LocalTransfer(bundle,self.origin,ttl=ttl)
                self.url=f'{self.origin}{prefix}pilot.html#nonce={self.transfer.nonce}&port={self.transfer.port}'
                self.timer=Timer(ttl,self.close)
                self.timer.daemon=True;self.timer.start()
            except BaseException:
                self.close()
                raise
        def close(self):
            with self.lock:
                if self.closed:return
                self.closed=True
            if self.timer:self.timer.cancel()
            if self.transfer:self.transfer.close()
            self.server.shutdown();self.server.server_close()

    return build_bundle, PilotSession


# J100: isolated development-only handoff. No publication or save.
_common_pilot_session = None
_common_pilot_runtime = None

def common_close_pilot():
    global _common_pilot_session
    session=_common_pilot_session
    _common_pilot_session=None
    if session is not None:
        session.close()

def common_pilot_identity(review):
    # The review belongs to the design active at its creation.
    doc=review.common_doc
    if review.graphics_closed or not doc.isValid or review.app.activeDocument!=doc:
        raise ValueError('Ha cambiado el documento. Reabre Despiece MM.')
    design=adsk.fusion.Design.cast(review.app.activeProduct)
    if not design or not design.isValid or design!=review.common_design:
        raise ValueError('Ha cambiado el diseño activo. Reabre Despiece MM.')
    data=doc.dataFile if doc.isSaved else None
    if data and data.id:
        return {'id':data.id,'revision':data.versionNumber}
    return None

def common_pilot_bundle(review, build_bundle, progress=None):
    """Run on the Fusion UI thread. Snapshot only; never save assignments or cloud data."""
    source=common_pilot_identity(review)
    payload=review.export_payload()
    files=ldh_planos.linked_plan_files(review.common_doc)
    if files:
        if source is None:raise ValueError('Guarda y sincroniza el diseño para vincular sus planos.')
        ldh_planos.check_plan_files(files)
    with tempfile.TemporaryDirectory(prefix='LDH_CONFIG_PILOT_') as folder:
        model=None
        if review.common_include_3d.value:
            title=(re.sub(r'[\\/:*?"<>|\x00-\x1f]','_',review.name.value.strip()).strip('. ') or 'Diseño')[:120].rstrip('. ')
            model=Path(folder)/(title+'.glb')
            def report(i,n,name):
                if progress:progress(i,n,name)
                if common_pilot_identity(review)!=source:raise ValueError('Cambió la revisión del diseño. Reabre Despiece MM.')
            eskala_export_glb(review.common_design,model,report)
        if common_pilot_identity(review)!=source:raise ValueError('Cambió la revisión del diseño. Reabre Despiece MM.')
        bundle=build_bundle(payload,files,model,source=source)
        if common_pilot_identity(review)!=source:raise ValueError('Cambió la revisión del diseño. Reabre Despiece MM.')
        return bundle

def deliver_common_pilot(review):
    global _common_pilot_session, _common_pilot_runtime
    if review.common_busy or review.graphics_closed:return
    ui=review.app.userInterface
    dlg=None
    review.common_busy=True
    review.graphics_busy=True
    try:
        # Only one transfer per add-in. Explicit retry replaces the previous local session.
        common_close_pilot()
        if _common_pilot_runtime is None:
            _common_pilot_runtime=_build_common_pilot_runtime()
        build_bundle,PilotSession=_common_pilot_runtime
        if review.common_include_3d.value:
            dlg=ui.createProgressDialog();dlg.isCancelButtonShown=True
            dlg.show('LDH · Preparando prueba local','Exportando 3D',0,100,0)
        def report(i,n,name):
            if dlg:
                dlg.progressValue=int(i/max(1,n)*95)
                dlg.message='Exportando '+name
                adsk.doEvents()
                if dlg.wasCancelled:raise InterruptedError('Exportación cancelada.')
        bundle=common_pilot_bundle(review,build_bundle,report)
        if dlg:dlg.progressValue=100;dlg.hide();dlg=None
        session=PilotSession(bundle)
        _common_pilot_session=session
        if not webbrowser.open(session.url,new=2):
            common_close_pilot()
            raise ValueError('No se pudo abrir la página local de Configuración.')
        # Remember reviewed links only for the same document, independently of receipt.
        common_pilot_identity(review)
        warnings=save_review_links(review)
        if warnings:ui.messageBox('\n'.join(warnings),'LDHconnect '+VERSION)
        # Only the browser declares successful validation, after receiving all bytes.
    except InterruptedError:
        pass
    except Exception as exc:
        common_close_pilot()
        ui.messageBox('Prueba local no completada: '+str(exc),'LDHconnect '+VERSION)
    finally:
        if dlg:
            try:dlg.hide()
            except Exception:pass
        review.graphics_busy=False
        review.common_busy=False


class ExecuteReview(adsk.core.CommandEventHandler):
    def __init__(self,review): super().__init__(); self.review=review
    def notify(self,args):
        if self.review.common_busy:return
        try: deliver_review(self.review)
        except Exception: _ui.messageBox(traceback.format_exc(),'LDHconnect '+VERSION)

class FailedDiagnostic(adsk.core.InputChangedEventHandler):
    def __init__(self,app,message): super().__init__(); self.app=app; self.message=message
    def notify(self,args):
        if args.input.id!='export_failed_diag': return
        try:
            path=diagnostic_path(self.app.userInterface,self.app.activeDocument.name)
            if not path: return
            from datetime import datetime, timezone
            budget={'triangles':DIAGNOSTIC_MESH_TRIANGLE_LIMIT,'faces':DIAGNOSTIC_FACE_LIMIT}
            bodies=[]; errors=[]
            try:
                bodies=[diagnostic_body(b,{'body':n,'mode':'not_analyzed'},budget) for b,v,n in design_bodies(self.app) if v]
            except Exception as exc: errors.append(diagnostic_error(exc))
            save_diagnostic(path,{'schema':DIAGNOSTIC_SCHEMA,'version':VERSION,'generated_utc':datetime.now(timezone.utc).isoformat(),'design':self.app.activeDocument.name,'status':'review_failed','report':diagnostic_error(self.message),'visible_bodies':bodies,'errors':errors})
            self.app.userInterface.messageBox('Informe de fallo guardado. Adjuntalo en el chat.')
        except Exception as exc: self.app.userInterface.messageBox('No se pudo guardar el informe: '+diagnostic_error(exc))

# Experimental manual cutting command. All BRep operations are transient.
def knife_add(a,b): return tuple(x+y for x,y in zip(a,b))
def knife_sub(a,b): return tuple(x-y for x,y in zip(a,b))
def knife_scale(a,k): return tuple(x*k for x in a)
def knife_dot(a,b): return sum(x*y for x,y in zip(a,b))
def knife_cross(a,b): return (a[1]*b[2]-a[2]*b[1],a[2]*b[0]-a[0]*b[2],a[0]*b[1]-a[1]*b[0])
def knife_unit(a):
    n=math.sqrt(knife_dot(a,a))
    if n<1e-10: raise ValueError('Direccion geometrica no valida.')
    return knife_scale(a,1/n)
def knife_xyz(p): return (p.x,p.y,p.z)
def knife_frame(a,b,d,e):
    # Two opposed straight, parallel edges of a rectangular finite blade.
    u=knife_unit(knife_sub(b,a))
    if knife_dot(knife_sub(e,d),u)<0: d,e=e,d
    l=math.sqrt(knife_dot(knife_sub(b,a),knife_sub(b,a)))
    tol=.01 # 0.1 mm in Fusion internal cm; small modelling tolerance
    delta=knife_sub(d,a)
    if abs(knife_dot(delta,u))>tol or math.sqrt(knife_dot(knife_sub(knife_sub(e,d),knife_sub(b,a)),knife_sub(knife_sub(e,d),knife_sub(b,a))))>tol:
        raise ValueError('Las aristas no forman un rectangulo de corte: longitudes %.2f / %.2f mm, desfase %.2f mm. Selecciona aristas opuestas y paralelas.'%(l*10,math.sqrt(knife_dot(knife_sub(e,d),knife_sub(e,d)))*10,abs(knife_dot(delta,u))*10))
    vraw=knife_sub(delta,knife_scale(u,knife_dot(delta,u)))
    w=math.sqrt(knife_dot(vraw,vraw))
    if w<tol: raise ValueError('Las dos aristas deben ser distintas.')
    v=knife_unit(vraw)
    c=knife_scale(knife_add(knife_add(a,b),knife_add(d,e)),.25)
    return c,u,v,knife_unit(knife_cross(u,v)),l,w

def knife_box(mgr,center,u,v,length,width,height):
    p=adsk.core.Point3D.create(*center)
    box=adsk.core.OrientedBoundingBox3D.create(p,adsk.core.Vector3D.create(*u),adsk.core.Vector3D.create(*v),length,width,height)
    result=mgr.createBox(box)
    if not result: raise ValueError('Fusion no pudo crear el volumen auxiliar.')
    return result

def knife_intersect(mgr,body,tool):
    result=mgr.copy(body)
    if not result or not result.isTemporary: raise ValueError('No se pudo obtener una copia temporal segura.')
    if not mgr.booleanOperation(result,tool,adsk.fusion.BooleanTypes.IntersectionBooleanType):
        raise ValueError('Interseccion no resuelta por Fusion; no se ha aplicado el corte.')
    return result

class KnifeSession:
    def __init__(self,command,app):
        self.app=app; self.root=adsk.fusion.Design.cast(app.activeProduct).rootComponent
        self.graphics=None; self.preview_ok=False; self.parts=[]; self.history=[]; self.records=[]; self.source=None; self.busy=False
        self.mgr=adsk.fusion.TemporaryBRepManager.get(); self.events=[]; self.hidden_source=False; self.original_light=None
        self.pending_frame=None; self.show_result=False; self.cut_requested=False
        self.command=command
        i=command.commandInputs
        i.addTextBoxCommandInput('knife_help','','J9 | Selecciona dos aristas del mismo cuerpo (el cuerpo se reconoce automaticamente). Sierra naranja. Pulsa CORTAR. El original se conserva.',4,True)
        self.edges=i.addSelectionInput('knife_edges','Dos aristas','Selecciona las dos aristas rectas enfrentadas')
        self.edges.addSelectionFilter('LinearEdges'); self.edges.setSelectionLimits(0,2)
        for id,label in [('knife_preview','Mostrar sierra'),('knife_apply','CORTAR'),('knife_next','Seguir cortando'),('knife_undo','Deshacer corte'),('knife_show','Ver resultado'),('knife_test','Autoprueba Fusion'),('knife_export','Guardar diagnostico JSON')]:
            i.addBoolValueInput(id,label,False,'',False)
        self.status=i.addTextBoxCommandInput('knife_status','Estado','Selecciona dos aristas del mismo cuerpo.',7,True)
        command.setDialogInitialSize(420,570)
    def say(self,s):
        self.events.append(str(s)); self.status.text=s
    def refresh(self):
        self.app.activeViewport.refresh()
    def clear(self):
        group=self.graphics
        self.graphics=None
        if group is not None:
            try:
                if group.isValid: group.deleteMe()
            except Exception as exc:
                # Fusion rolls back graphics between command previews. Never reuse that handle.
                self.events.append('Grupo anterior descartado: '+diagnostic_error(exc))
    def restore_source(self):
        if self.hidden_source and self.source:
            self.source.isLightBulbOn=self.original_light
            self.hidden_source=False
    def count_pieces(self):
        return sum(b.lumps.count for b in self.parts)
    def draw_line(self,points,color,weight=4):
        # Same graphics path as the existing Despiece mm highlight.
        values=[q for i in range(len(points)-1) for p in (points[i],points[i+1]) for q in p]
        coords=adsk.fusion.CustomGraphicsCoordinates.create(values)
        g=self.graphics.addLines(coords,list(range(len(values)//3)),False)
        if g is None: raise ValueError('Fusion no creo las lineas del sierra.')
        g.color=adsk.fusion.CustomGraphicsShowThroughColorEffect.create(adsk.core.Color.create(*color),.85)
        g.weight=weight; g.depthPriority=10; g.isSelectable=False
    def draw_blade(self,frame,confirmed=False):
        c,u,v,n,l,w=frame; a=l/2; b=w/2
        corners=[knife_add(c,knife_add(knife_scale(u,x*a),knife_scale(v,y*b))) for x,y in [(-1,-1),(1,-1),(1,1),(-1,1)]]
        color=(255,135,0,255) if not confirmed else (40,180,90,255)
        self.draw_line(corners+[corners[0]],color,8)
        # Explicit cross lines make the bounded surface visible even without mesh.
        self.draw_line([corners[0],corners[2]],color,3)
        self.draw_line([corners[1],corners[3]],color,3)
        try:
            coords=adsk.fusion.CustomGraphicsCoordinates.create([q for p in corners for q in p])
            g=self.graphics.addMesh(coords,[0,1,2,0,2,3,2,1,0,3,2,0],[],[])
            if g is None: raise ValueError('addMesh devolvio null')
            g.isSelectable=False
            g.color=adsk.fusion.CustomGraphicsShowThroughColorEffect.create(adsk.core.Color.create(*color),.65)
            g.setOpacity(.60,True)
        except Exception as exc:
            self.events.append('Malla no disponible; contorno visible: '+diagnostic_error(exc))
    def redraw(self,frame=None,show=False):
        self.clear()
        if not show and frame is None and not self.records:
            self.restore_source(); self.refresh(); return
        self.root=adsk.fusion.Design.cast(self.app.activeProduct).rootComponent
        groups=self.root.customGraphicsGroups
        before=groups.count
        self.graphics=groups.add()
        if self.graphics is None and groups.count>before:
            self.graphics=groups.item(groups.count-1)
        self.events.append('Grupo grafico: antes=%s despues=%s tipo=%s'%(before,groups.count,type(self.graphics).__name__))
        if self.graphics is None: raise ValueError('Fusion no creo el grupo grafico.')
        if show:
            for body in self.parts:
                g=self.graphics.addBRepBody(body)
                if g is None: raise ValueError('Fusion no pudo visualizar el resultado temporal.')
                g.isSelectable=False; g.color=adsk.fusion.CustomGraphicsSolidColorEffect.create(adsk.core.Color.create(100,160,220,255))
            if self.source:
                if not self.hidden_source:
                    self.original_light=self.source.isLightBulbOn
                self.hidden_source=True
                self.source.isLightBulbOn=False
        else:
            self.restore_source()
        for record in self.records: self.draw_blade(record['frame_cm'],True)
        if frame: self.draw_blade(frame)
        self.refresh()
    def two_edges(self): return self.edges.selectionCount==2
    def frame(self):
        if not self.two_edges(): raise ValueError('Selecciona exactamente dos aristas rectas. Seleccionadas: %d/2.'%self.edges.selectionCount)
        edges=[adsk.fusion.BRepEdge.cast(self.edges.selection(j).entity) for j in range(2)]
        if any(not e or not adsk.core.Line3D.cast(e.geometry) for e in edges): raise ValueError('Las dos selecciones deben ser aristas rectas.')
        body=edges[0].body
        if not body or edges[1].body!=body: raise ValueError('Las aristas deben pertenecer al mismo cuerpo.')
        if body.assemblyContext or body.parentComponent!=self.root: raise ValueError('Esta prueba admite cuerpos del componente raiz.')
        if self.source and body!=self.source and self.records: raise ValueError('Finaliza esta sesion antes de cortar otro cuerpo.')
        if self.source!=body:
            copy=self.mgr.copy(body)
            if not copy or not copy.isTemporary or not copy.isSolid: raise ValueError('No se pudo copiar el solido.')
            self.source=body; self.original_light=body.isLightBulbOn; self.parts=[copy]; self.history=[]; self.records=[]
        points=[knife_xyz(p.geometry) for e in edges for p in (e.startVertex,e.endVertex)]
        self.events.append('Aristas cm: '+str(points))
        return knife_frame(*points)
    def apply(self):
        frame=self.frame()
        self.events.append('CORTAR: geometria validada; grafico previo=%s'%self.preview_ok)
        if any(r['frame_cm']==frame for r in self.records): raise ValueError('Este corte ya esta aplicado. Pulsa Seguir cortando.')
        c,u,v,n,l,w=frame
        kerf=.01 # cm; 0.1 mm virtual only, not a fabrication dimension
        tool=knife_box(self.mgr,c,u,v,l,w,kerf)
        old=self.parts[0]; result=self.mgr.copy(old)
        if not result or not result.isTemporary: raise ValueError('No se pudo obtener copia temporal.')
        if not self.mgr.booleanOperation(result,tool,adsk.fusion.BooleanTypes.DifferenceBooleanType): raise ValueError('Fusion rechazo la resta local. El original no ha cambiado.')
        removed=old.volume-result.volume
        if not result.isSolid or result.lumps.count<1 or removed<=1e-8 or removed>l*w*kerf+max(1e-6,l*w*kerf*1e-5): raise ValueError('Corte sin material o volumen inesperado. No se ha aplicado.')
        count=result.lumps.count
        self.history.append(self.parts[:]); self.parts=[result]; self.preview_ok=False
        self.records.append({'frame_cm':frame,'origin_mm':list(knife_scale(c,10)), 'edge_direction':list(u),'plane_normal':list(n),'blade_length_mm':l*10,'blade_width_mm':w*10,'virtual_kerf_mm':kerf*10,'removed_mm3':removed*1000,'connected_pieces':count})
        self.pending_frame=None; self.show_result=True
        self.say('Corte %d aplicado. %d zonas conectadas. Material virtual retirado: %.3f mm3. Pulsa Seguir cortando para elegir otras aristas.'%(len(self.records),count,removed*1000))
    def export(self):
        dlg=self.app.userInterface.createFileDialog(); dlg.title='Guardar diagnostico sierra virtual'; dlg.filter='JSON (*.json)'; dlg.initialFilename='LDH_sierra_J9.json'
        if dlg.showSave()!=adsk.core.DialogResults.DialogOK: return
        path=dlg.filename
        if not path.lower().endswith('.json'): path+='.json'
        with open(path,'w',encoding='utf-8') as f: json.dump({'schema':'ldh-knife-test-2','version':VERSION,'fusion_version':self.app.version,'body':self.source.name if self.source else None,'selected_edges':self.edges.selectionCount,'cuts':self.records,'virtual_parts':self.count_pieces(),'events':self.events,'not_for_production':True},f,ensure_ascii=False,indent=2)
        self.say('Diagnostico JSON guardado. No enviado a LDH.')
    def preview(self):
        # Only record data here. Fusion owns the preview transaction and will recreate graphics.
        self.preview_ok=False; self.show_result=False; self.pending_frame=None
        self.pending_frame=self.frame()
        self.say('Sierra: %.2f x %.2f mm. Comprueba la superficie naranja y pulsa CORTAR.'%(self.pending_frame[4]*10,self.pending_frame[5]*10))
    def render_preview(self):
        # Read live selections here, not only from inputChanged. Fusion owns this transaction.
        try:
            self.edges=adsk.core.SelectionCommandInput.cast(self.command.commandInputs.itemById('knife_edges'))
            count=self.edges.selectionCount
            self.events.append('executePreview: aristas=%d solicitud=%s resultado=%s'%(count,self.cut_requested,self.show_result))
            if self.cut_requested:
                self.cut_requested=False
                self.apply()
            elif not self.show_result:
                self.pending_frame=self.frame() if count==2 else None
            self.preview_ok=False
            self.redraw(self.pending_frame,show=self.show_result)
            self.preview_ok=self.pending_frame is not None and not self.show_result
            if self.preview_ok:
                self.say('Sierra visible: %.2f x %.2f mm. Pulsa CORTAR.'%(self.pending_frame[4]*10,self.pending_frame[5]*10))
            self.events.append('executePreview: grafico actualizado; sierra=%s resultado=%s'%(self.preview_ok,self.show_result))
        except Exception as exc:
            self.cut_requested=False
            self.say('Error sierra: '+diagnostic_error(exc))
            self.events.append(diagnostic_error(traceback.format_exc()))
            try: self.restore_source(); self.clear()
            except Exception as cleanup: self.events.append('Limpieza: '+diagnostic_error(cleanup))
    def self_test(self):
        # Synthetic 40 mm square bar, entirely transient. No document bodies.
        u=(1.,0.,0.); v=(0.,1.,0.); z=(0.,0.,1.)
        sample=knife_box(self.mgr,(0.,0.,0.),u,v,4.,4.,10.)
        tool=knife_box(self.mgr,(0.,0.,0.),u,v,4.,4.,.01)
        old=sample.volume; ok=self.mgr.booleanOperation(sample,tool,adsk.fusion.BooleanTypes.DifferenceBooleanType)
        if not ok or not sample.isSolid or sample.lumps.count!=2 or abs(old-sample.volume-.16)>.001:
            raise ValueError('Autoprueba booleana fallida: resultado=%s, zonas=%s'%(ok,sample.lumps.count))
        self.say('AUTOPRUEBA: corte local correcto, 2 piezas temporales; no se ha tocado el modelo.')
        self.app.userInterface.messageBox(self.status.text)
    def changed(self,id):
        self.events.append('inputChanged: '+str(id))
        if self.busy: return
        self.busy=True
        try:
            self.edges=adsk.core.SelectionCommandInput.cast(self.command.commandInputs.itemById('knife_edges'))
            if id=='knife_edges':
                self.preview_ok=False; self.show_result=False; self.pending_frame=None
                self.say('Aristas seleccionadas: %d/2.'%self.edges.selectionCount)
            elif id=='knife_preview':
                self.show_result=False; self.say('Solicitada previsualizacion.')
            elif id=='knife_apply':
                if not self.two_edges(): raise ValueError('Selecciona dos aristas antes de cortar.')
                self.cut_requested=True; self.say('Corte solicitado; esperando executePreview.')
            elif id=='knife_next':
                self.preview_ok=False; self.pending_frame=None; self.show_result=False; self.edges.clearSelection(); self.edges.hasFocus=True
                self.say('Selecciona otras dos aristas del mismo cuerpo.')
            elif id=='knife_undo':
                if self.history:
                    self.preview_ok=False; self.pending_frame=None; self.show_result=True; self.parts=self.history.pop(); self.records.pop()
                    self.say('Corte deshecho. %d zonas conectadas.'%self.count_pieces())
                else: self.say('No hay cortes para deshacer.')
            elif id=='knife_show':
                if not self.parts: raise ValueError('No hay cuerpo temporal. Selecciona dos aristas.')
                self.preview_ok=False; self.pending_frame=None; self.show_result=True
            elif id=='knife_test': self.self_test()
            elif id=='knife_export': self.export()
        except Exception as exc:
            self.cut_requested=False; self.preview_ok=False
            self.say('Error '+id+': '+diagnostic_error(exc)); self.events.append(diagnostic_error(traceback.format_exc()))
        finally: self.busy=False

class KnifeChanged(adsk.core.InputChangedEventHandler):
    def __init__(self,session): super().__init__(); self.session=session
    def notify(self,args):
        try: self.session.changed(args.input.id)
        except Exception: self.session.events.append(traceback.format_exc())
class KnifePreview(adsk.core.CommandEventHandler):
    def __init__(self,session): super().__init__(); self.session=session
    def notify(self,args):
        self.session.render_preview()
        # Never commit the preview as a permanent document edit.
        args.isValidResult=False
class KnifeDestroy(adsk.core.CommandEventHandler):
    def __init__(self,session): super().__init__(); self.session=session
    def notify(self,args):
        try: self.session.restore_source(); self.session.clear(); self.session.parts=[]; self.session.history=[]; self.session.records=[]; self.session.app.activeViewport.refresh()
        except Exception: pass


# J10: marked local cuts; native Fusion split on a separate, unsaved design.
def saw_corners(frame):
    c,u,v,n,l,w=frame
    return [knife_add(c,knife_add(knife_scale(u,x*l/2),knife_scale(v,y*w/2))) for x,y in [(-1,-1),(1,-1),(1,1),(-1,1)]]

def saw_key(frame):
    return tuple(sorted(tuple(round(x,6) for x in p) for p in saw_corners(frame)))

def saw_sheet(mgr,frame):
    corners=saw_corners(frame)
    curves=[adsk.core.Line3D.create(adsk.core.Point3D.create(*p),adsk.core.Point3D.create(*corners[(i+1)%4])) for i,p in enumerate(corners)]
    wire,_=mgr.createWireFromCurves(curves)
    if wire is None: raise RuntimeError('No se pudo crear el contorno de sierra.')
    face=mgr.createFaceFromPlanarWires([wire])
    if face is None: raise RuntimeError('No se pudo crear la superficie limitada.')
    return face

def saw_bodies(root):
    return [root.bRepBodies.item(i) for i in range(root.bRepBodies.count) if root.bRepBodies.item(i).isSolid and not root.bRepBodies.item(i).name.startswith("LDH SIERRA AUX ")]

def saw_insert_tool(design,root,temporary,label):
    if design.designType==adsk.fusion.DesignTypes.DirectDesignType:
        body=root.bRepBodies.add(temporary)
    else:
        base=root.features.baseFeatures.add()
        base.name='LDH SIERRA '+label
        if not base.startEdit(): raise RuntimeError('No se pudo editar la operacion auxiliar.')
        try:
            source=root.bRepBodies.add(temporary,base)
            if source is None: raise RuntimeError('No se pudo insertar la herramienta auxiliar.')
        finally:
            base.finishEdit()
        body=base.bodies.item(0) if base.bodies.count else None
    if body is None: raise RuntimeError('Fusion no devolvio la herramienta auxiliar.')
    body.name='LDH SIERRA AUX '+label
    if not body.isSolid and label.casefold().startswith('superficie'):
        try: body.attributes.add('LDHconnect','sierra_aux_surface_v1','1')
        except Exception: pass  # The reserved name is the fallback identity.
    return body

def saw_dispose_tool(design,body):
    if body is None or not body.isValid: return
    if design.designType==adsk.fusion.DesignTypes.DirectDesignType:
        body.deleteMe()
    else:
        # Preserve feature dependencies in the parametric history.
        body.isLightBulbOn=False

# J58: group only hidden, named, non-solid SIERRA tools in their own component.
# No geometry is deleted, copied, moved to a component or made visible.
_SAW_AUX_FOLDER = 'SIERRA - Elementos auxiliares'

def saw_is_aux_surface(body):
    # Never act on solids, even if they inherit a tool's name or attributes.
    if body is None or not body.isValid or body.isSolid: return False
    if body.name.casefold().startswith('ldh sierra aux superficie'): return True
    try:
        marker=body.attributes.itemByName('LDHconnect','sierra_aux_surface_v1')
        return marker is not None and marker.value=='1'
    except Exception: return False

def saw_is_hidden_aux_surface(body,root):
    return saw_is_aux_surface(body) and not body.isLightBulbOn

def saw_hide_aux_surfaces(root,logs):
    # A native split can retain its surface dependency. Only hide our own
    # non-solid cutting tools; never delete a feature or change a real piece.
    hidden=0; errors=[]
    try:
        bodies=root.bRepBodies
        for i in range(bodies.count):
            try:
                body=bodies.item(i)
                if not saw_is_aux_surface(body): continue
                if body.isLightBulbOn:
                    body.isLightBulbOn=False
                    hidden+=1
                if body.isLightBulbOn or body.isVisible:
                    errors.append(body.name+': sigue visible.')
            except Exception as exc:
                errors.append('Superficie auxiliar: '+diagnostic_error(exc))
    except Exception as exc:
        errors.append('Lectura de superficies SIERRA: '+diagnostic_error(exc))
    # An exclusively auxiliary folder may be hidden as an additional safeguard.
    # Never hide a folder containing a solid or a user-created surface.
    try:
        groups=root.bodyGroups
        for i in range(groups.count):
            group=groups.item(i)
            if group.name!=_SAW_AUX_FOLDER or not group.count: continue
            members=[group.item(j) for j in range(group.count)]
            if all(saw_is_aux_surface(b) for b in members):
                if group.isLightBulbOn: group.isLightBulbOn=False
                if group.isLightBulbOn:
                    errors.append('Carpeta auxiliar SIERRA: sigue activa.')
    except Exception as exc:
        errors.append('Carpeta auxiliar SIERRA: '+diagnostic_error(exc))
    if hidden: logs.append('SIERRA: %d superficies auxiliares ocultadas.'%hidden)
    logs.extend(errors)
    return errors

def saw_group_aux_surfaces(root,logs):
    candidates=[]; skipped=0; moved=0; errors=[]; total=0; confirmed=0
    errors.extend(saw_hide_aux_surfaces(root,logs))
    try:
        bodies=root.bRepBodies
        for i in range(bodies.count):
            try:
                body=bodies.item(i)
                if saw_is_hidden_aux_surface(body,root): candidates.append(body)
            except Exception as exc:
                skipped+=1; errors.append('Lectura de cuerpo: '+diagnostic_error(exc))
        total=len(candidates)
        if candidates:
            groups=root.bodyGroups
            matches=[groups.item(i) for i in range(groups.count) if groups.item(i).name==_SAW_AUX_FOLDER]
            if len(matches)>1: raise RuntimeError('Hay varias carpetas auxiliares con el mismo nombre.')
            group=matches[0] if matches else groups.add(_SAW_AUX_FOLDER)
            if group is None or not group.isValid: raise RuntimeError('Fusion no creo la carpeta.')
            members=[group.item(i) for i in range(group.count)]
            if any(not saw_is_hidden_aux_surface(b,root) for b in members):
                raise RuntimeError('La carpeta contiene otros elementos; no se modifica.')
            for body in candidates:
                try:
                    if any(body==b for b in members): continue
                    before=group.count
                    result=group.add(body)
                    members=[group.item(i) for i in range(group.count)]
                    if result is False or not any(body==b for b in members):
                        raise RuntimeError('Fusion no confirmo la pertenencia a la carpeta.')
                    if group.count>before: moved+=1
                except Exception as exc:
                    errors.append(body.name+': '+diagnostic_error(exc))
            confirmed=sum(any(body==b for b in members) for body in candidates)
    except Exception as exc:
        errors.append(diagnostic_error(exc))
    errors.extend(saw_hide_aux_surfaces(root,logs))
    report={'found':total,'moved':moved,'confirmed':confirmed,'skipped':skipped,'errors':errors}
    logs.append(saw_aux_report_text(report))
    return report

def saw_aux_report_text(report):
    msg='SIERRA auxiliares: %d detectados, %d en carpeta, %d nuevos.'%(report['found'],report['confirmed'],report['moved'])
    if report['skipped']: msg+=' %d cuerpos no comprobados.'%report['skipped']
    if report['errors']: msg+=' Error: '+report['errors'][0]
    elif not report['found']: msg+=' No hay superficies auxiliares ocultas con nombre SIERRA.'
    return msg

# J59: browser-only folders, keyed by verified SIERRA origin UUID.
# Never infer a model from its dimensions, color or a name prefix.
def saw_model_group_id(group):
    attr=group.attributes.itemByName('LDHconnect','sierra_model_folder_v1')
    return str(attr.value) if attr is not None else ''

def saw_model_report_text(report):
    msg='SIERRA modelos: %d modelos, %d/%d cuerpos en carpeta, %d nuevos.'%(report['models'],report['confirmed'],report['found'],report['moved'])
    if report['untracked']: msg+=' %d solidos sin procedencia SIERRA quedan intactos.'%report['untracked']
    if report['errors']: msg+=' Avisos: %d. '%len(report['errors'])+report['errors'][0]
    return msg

def saw_group_model_bodies(root,logs):
    report={'models':0,'found':0,'confirmed':0,'moved':0,'untracked':0,'errors':[]}
    errors=report['errors']; origins={}
    try:
        for b in saw_bodies(root):
            if not b.isValid: continue
            origin=saw_read_origin(b)
            if origin is None:
                report['untracked']+=1; continue
            entry=origins.setdefault(origin['id'],{'name':origin['name'],'bodies':[],'names':set()})
            entry['bodies'].append(b); entry['names'].add(origin['name'])
        report['models']=len(origins); report['found']=sum(len(v['bodies']) for v in origins.values())
        if not origins:
            logs.append(saw_model_report_text(report)); return report
        groups=root.bodyGroups
        top=[groups.item(i) for i in range(groups.count)]
        # Index direct membership also in nested user folders. Never steal
        # a body from a user-created folder or mix it with another origin.
        all_groups=[]; memberships=[]
        def visit(group):
            all_groups.append(group)
            children=[group.groups.item(i) for i in range(group.groups.count)]
            for i in range(group.count):
                item=group.item(i)
                if not any(item==child for child in children): memberships.append((item,group))
            for child in children: visit(child)
        for group in top: visit(group)
        for origin_id,entry in sorted(origins.items(),key=lambda x:(x[1]['name'].casefold(),x[0])):
            name=entry['name']; bodies=entry['bodies']
            try:
                if len(entry['names'])!=1: raise RuntimeError('Nombres de procedencia contradictorios.')
                matches=[g for g in all_groups if saw_model_group_id(g)==origin_id]
                if len(matches)>1: raise RuntimeError('Varias carpetas tienen la misma procedencia.')
                group=matches[0] if matches else None
                if group is not None:
                    if not any(group==g for g in top): raise RuntimeError('La carpeta SIERRA esta dentro de otra carpeta; se respeta su ubicacion.')
                    for i in range(group.count):
                        item=group.item(i)
                        if not any(item==b for b in bodies): raise RuntimeError('La carpeta contiene elementos ajenos; no se modifica.')
                movable=[]
                for b in bodies:
                    owners=[g for item,g in memberships if item==b]
                    if group is not None and any(g==group for g in owners):
                        report['confirmed']+=1; continue
                    if owners:
                        errors.append(b.name+': ya pertenece a otra carpeta; se respeta.'); continue
                    movable.append(b)
                if not movable: continue
                if group is None:
                    # Even equal names with different UUIDs must never merge.
                    taken={str(g.name).casefold() for g in top}
                    label=name; suffix=2
                    while label.casefold() in taken or label.casefold()==_SAW_AUX_FOLDER.casefold():
                        label='%s (%d)'%(name,suffix); suffix+=1
                    group=groups.add(label)
                    if group is None or not group.isValid: raise RuntimeError('Fusion no creo la carpeta.')
                    group.attributes.add('LDHconnect','sierra_model_folder_v1',origin_id)
                    if saw_model_group_id(group)!=origin_id: raise RuntimeError('Fusion no confirmo la identidad de la carpeta.')
                    top.append(group); all_groups.append(group)
                for b in movable:
                    try:
                        # Do not silently hide a visible body inside an off folder.
                        if not group.isLightBulbOn and b.isLightBulbOn:
                            raise RuntimeError('Carpeta oculta: activa su bombilla para incorporar esta pieza.')
                        before=group.count
                        result=group.add(b)
                        members=[group.item(i) for i in range(group.count)]
                        if result is False or not any(b==member for member in members):
                            raise RuntimeError('Fusion no confirmo la pertenencia a la carpeta.')
                        report['confirmed']+=1
                        if group.count>before: report['moved']+=1
                        memberships.append((b,group))
                    except Exception as exc: errors.append(b.name+': '+diagnostic_error(exc))
            except Exception as exc: errors.append(name+': '+diagnostic_error(exc))
    except Exception as exc: errors.append(diagnostic_error(exc))
    logs.append(saw_model_report_text(report))
    return report

def saw_volume(bodies):
    return sum(b.volume for b in bodies)

def saw_geometry(body):
    box=body.orientedMinimumBoundingBox
    u=knife_unit(knife_xyz(box.lengthDirection)); v=knife_unit(knife_xyz(box.widthDirection)); z=knife_unit(knife_cross(u,v))
    return (knife_xyz(box.centerPoint),(u,v,z),(box.length,box.width,box.height))

# Fusion works in centimetres. The local separation slot is 0.001 cm.
# Allow only the equivalent of two slots in the axial measurement; transverse
# dimensions are much stricter. Never classify by dimensions alone.
_SAW_AXIAL_TOL_CM = .002
_SAW_TRANSVERSE_TOL_CM = .001

def saw_precise_volume(body):
    try:
        props=body.getPhysicalProperties(adsk.fusion.CalculationAccuracy.VeryHighCalculationAccuracy)
        if props is not None and props.volume>0: return float(props.volume)
    except Exception: pass
    return float(body.volume)

def saw_compare_limits(da,db,va,vb):
    a=sorted(da,reverse=True); b=sorted(db,reverse=True)
    if any(abs(x-y)>t for x,y,t in zip(a,b,(_SAW_AXIAL_TOL_CM,_SAW_TRANSVERSE_TOL_CM,_SAW_TRANSVERSE_TOL_CM))):
        return None
    # Bound allowed end material difference by the actual average section,
    # rather than permitting an error proportional to the entire long bar.
    section=max(va/max(a[0],1e-9),vb/max(b[0],1e-9))
    # Compensate only the measured transverse loss from the virtual slot.
    transverse_loss=max(a[0],b[0])*(max(a[2],b[2])*abs(a[1]-b[1])+max(a[1],b[1])*abs(a[2]-b[2]))
    limit=max(1e-7,section*_SAW_AXIAL_TOL_CM+transverse_loss, max(va,vb)*1e-8)
    return limit

# J37: compare the stock section and the two manufacturing cut planes.
# Holes, blind hole depths and tiny side scars are not stock-cut geometry.
# All coordinates are in cm. Plane equations are independent of face normal sign.
def saw_cut_descriptor(center,axes,dims,faces,vertices,axis_order=None):
    order=axis_order if axis_order is not None else sorted(range(3),key=lambda i:dims[i],reverse=True)
    k,i,j=order; length,w,h=(dims[x] for x in order)
    if min(length,w,h)<=0 or (axis_order is None and length<1.5*w): return None
    u,v,z=axes[k],axes[i],axes[j]
    if knife_dot(knife_cross(u,v),z)<0: z=knife_scale(z,-1)
    frame=(u,v,z)
    local=lambda p: tuple(knife_dot(knife_sub(p,center),a) for a in frame)
    pts=[local(p) for p in vertices]
    if not pts: return None
    section='rect'; cylinder=False; side_support=[0.,0.,0.,0.]
    for kind,n,p,area,radius in faces:
        q=local(p)
        if kind=='cylinder' and abs(knife_dot(n,u))>.9999 and abs(2*radius-w)<.002 and abs(2*radius-h)<.002 and math.hypot(q[1],q[2])<.002 and area>length*h:
            cylinder=True
        if kind!='plane': continue
        for m in (1,2):
            if abs(knife_dot(n,frame[m]))>.9999 and abs(abs(q[m])-(w if m==1 else h)/2)<.002:
                side_support[2*(m-1)+int(q[m]>0)]+=area
    if cylinder: section='round'
    elif not all(a>=.35*length*(h if t<2 else w) for t,a in enumerate(side_support)): return None
    area_stock=(math.pi*w*h/4 if cylinder else w*h)
    ends={-1:[],1:[]}
    for kind,n,p,area,radius in faces:
        if kind!='plane': continue
        n0,n1,n2=(knife_dot(n,a) for a in frame)
        if abs(n0)<.1 or area*abs(n0)<.2*area_stock: continue
        q=local(p); intercept=q[0]+(n1*q[1]+n2*q[2])/n0
        slope1=-n1/n0; slope2=-n2/n0
        side=1 if intercept>=0 else -1
        if abs(intercept)<.2*length: continue
        # An exterior cap supports the entire solid; internal drill bottoms and
        # shallow scar walls fail this half-space test.
        if any(side*(x-intercept-slope1*y-slope2*z0)>.002 for x,y,z0 in pts): continue
        ends[side].append((area*abs(n0),(intercept,slope1,slope2)))
    if not ends[-1] or not ends[1]: return None
    caps=tuple(max(ends[side],key=lambda t:t[0])[1] for side in (-1,1))
    return (section,(length,w,h),caps)

def saw_stock_descriptor(body):
    center,axes,dims=saw_geometry(body)
    faces=[]
    for f in body.faces:
        g=f.geometry; plane=adsk.core.Plane.cast(g); cyl=adsk.core.Cylinder.cast(g)
        if plane is not None: faces.append(('plane',knife_xyz(plane.normal),knife_xyz(plane.origin),f.area,0.))
        elif cyl is not None: faces.append(('cylinder',knife_xyz(cyl.axis),knife_xyz(cyl.origin),f.area,cyl.radius))
    return saw_cut_descriptor(center,axes,dims,faces,[knife_xyz(v.geometry) for v in body.vertices])

def short_stock_descriptors(body):
    center,axes,dims=saw_geometry(body)
    faces=[]
    for f in body.faces:
        g=f.geometry; plane=adsk.core.Plane.cast(g); cyl=adsk.core.Cylinder.cast(g)
        if plane is not None: faces.append(('plane',knife_xyz(plane.normal),knife_xyz(plane.origin),f.area,0.))
        elif cyl is not None: faces.append(('cylinder',knife_xyz(cyl.axis),knife_xyz(cyl.origin),f.area,cyl.radius))
    vertices=[knife_xyz(v.geometry) for v in body.vertices]
    result=[]
    for k in range(3):
        i,j=sorted((x for x in range(3) if x!=k),key=lambda x:dims[x],reverse=True)
        d=saw_cut_descriptor(center,axes,dims,faces,vertices,(k,i,j))
        if d: result.append(d)
    return result

def review_stock_agrees(proof,detail):
    if not proof: return False
    a,b,length,axis=proof
    A,B,seg,_,_,_=detail
    if max(abs(x-y) for x,y in zip(sorted((a,b)),sorted((A,B))))>.02: return False
    if abs(length-round(distance(*seg),2))>.021: return False
    # Compare direction as well as length; the original visual axis may be
    # slightly displaced by a saw scar, without changing the commercial cut.
    return abs(knife_dot(knife_unit(knife_sub(*axis)),knife_unit(knife_sub(*seg))))>.99999

def independent_rectangular_stock(body,profile_sections):
    if not body.isSolid or body.isSheetMetal or body.lumps.count!=1: return None
    if not saw_rectangular_envelope(body): return None
    descriptor=saw_stock_descriptor(body)
    if not descriptor or descriptor[0]!='rect': return None
    length,w,h=descriptor[1]
    a,b=sorted((round(w*10,2),round(h*10,2)),reverse=True)
    # Only use a catalog-supported section, not an arbitrary flat or plate.
    if not any(abs(a-A)<=.2 and abs(b-B)<=.2 for A,B in profile_sections): return None
    if b<=a/3: return None  # preserve existing flat/profile ambiguity workflow
    center,axes,dims=saw_geometry(body)
    axis=axes[max(range(3),key=lambda i:dims[i])]
    seg=tuple(tuple((center[k]+sign*length/2*axis[k])*10 for k in range(3)) for sign in (-1,1))
    return a,b,round(length*10,2),seg

def saw_cut_equal(a,b):
    if a[0]!=b[0]: return False
    la,wa,ha=a[1]; lb,wb,hb=b[1]
    if abs(la-lb)>_SAW_AXIAL_TOL_CM: return False
    # Proper rotations only; reversing the longitudinal axis requires reversing
    # one transverse axis. Never use a mirror transformation.
    for axial in (-1,1):
        for swap in (False,True):
            if abs(wa-(hb if swap else wb))>_SAW_TRANSVERSE_TOL_CM or abs(ha-(wb if swap else hb))>_SAW_TRANSVERSE_TOL_CM: continue
            for sy in (-1,1):
                sz=axial*sy*(-1 if swap else 1)
                ok=True
                for idx,(x,p,q) in enumerate(a[2]):
                    X,P,Q=b[2][idx if axial==1 else 1-idx]
                    pp,qq=(q*sz*axial,p*sy*axial) if swap else (p*sy*axial,q*sz*axial)
                    if abs(axial*x-X)>.002 or abs(pp-P)>.001 or abs(qq-Q)>.001: ok=False; break
                if ok: return True
    # Circular stock has no discrete transverse orientation. Compare two cut
    # slopes by their magnitudes and relative signed angle under proper rotation.
    if a[0]=='round' and abs(wa-wb)<=_SAW_TRANSVERSE_TOL_CM and abs(ha-hb)<=_SAW_TRANSVERSE_TOL_CM:
        for axial in (-1,1):
            aa=a[2]; bb=b[2] if axial==1 else b[2][::-1]
            if any(abs(axial*x[0]-y[0])>.002 for x,y in zip(aa,bb)): continue
            va=[(x[1],x[2]) for x in aa]; vb=[(x[1],x[2]) for x in bb]
            if any(abs(math.hypot(*x)-math.hypot(*y))>.001 for x,y in zip(va,vb)): continue
            if abs(knife_dot(*va)-knife_dot(*vb))>.001: continue
            if abs(axial*(va[0][0]*va[1][1]-va[0][1]*va[1][0])-(vb[0][0]*vb[1][1]-vb[0][1]*vb[1][0]))>.001: continue
            return True
    return False

# J50: shared visual grouping with LDH. Never changes the cutting recipe.
CUT_GROUP_PALETTE = ['#286b98', '#a46c24', '#287e65', '#7853a3', '#a64f45', '#387c86', '#8b7520', '#5552a0', '#a13f78', '#407841', '#a35924', '#4a647e', '#85613a', '#426eaa', '#9a4252', '#44785d', '#786b37', '#5b5489', '#826080', '#9a4f18', '#20f0f0', '#f0a2f0', '#20f020', '#bcd66e', '#f020f0', '#3af088', '#f08888', '#6ea2f0', '#5420f0', '#f0bc20', '#f02020', '#88d620', '#a254f0', '#88d6bc', '#20bcbc', '#f054bc', '#f02088', '#206ef0', '#3abc54', '#a220bc', '#88a254', '#f06e3a', '#f0bca2', '#20a220', '#6ebc88', '#6ef054', '#d6a254', '#203a6e', '#20a2f0', '#f03a54', '#f06ef0', '#203abc', '#a288d6', '#bc6ea2', '#6e2088', '#6ea220', '#6ed6f0', '#a22020', '#5454d6', '#203af0', '#20bc88', '#20f054', '#20f0bc', '#54a2bc', '#a220f0', '#a2bcf0', '#bc6e6e', '#bca220', '#f020bc', '#f05488', '#f088bc', '#bcd63a', '#bc2054', '#3a88d6', '#3ad6d6', '#54a26e', '#54d63a', '#54d66e', '#54d6a2', '#6e6ef0', '#883ad6', '#bc3aa2', '#d63ad6', '#f0bc6e', '#6e3a20', '#206e20', '#6e20bc', '#6ef088', '#88d66e', '#a254bc', '#d65420', '#882054', '#6e6ebc', '#2054d6', '#20a26e', '#20a2a2', '#20d63a', '#20d66e', '#20d6a2', '#54f020', '#54f0bc', '#6e88d6', '#6ebcd6', '#88bc3a', '#bc2088', '#bc883a', '#f03aa2', '#f06e6e', '#f06ea2', '#f08820', '#546e20', '#3a8820', '#3abc20', '#3abcf0', '#543abc', '#a2bc6e', '#bc3a20', '#bc6ed6', '#bca2f0', '#d65454', '#d654f0', '#d688f0', '#d6a288', '#f08854', '#bc5488', '#6e883a', '#5488a2', '#2088bc', '#3a3a88', '#3a3ad6', '#3a54bc', '#3a54f0', '#3aa23a', '#3aa288', '#3abca2', '#3af03a', '#5488f0', '#6e3af0', '#6ebc54', '#8820a2', '#886ed6', '#8888f0', '#88a2d6', '#88f03a', '#a2206e', '#a26e54', '#a2a23a', '#a2bc20', '#a2d654', '#a2d688', '#bc20d6', '#bc3af0', '#bca26e', '#bcbc54', '#d6203a', '#d6206e', '#d620a2', '#d63a88', '#d654a2', '#d66e88', '#d66ebc', '#d6886e', '#d688a2', '#d6bc3a', '#d6d620', '#d6d654', '#f0a23a', '#20883a', '#205488', '#206ebc', '#2088f0', '#20bc3a', '#20d6f0', '#3a6ed6', '#3aa2d6', '#3ad620', '#3ad654', '#3ad688', '#3af0d6', '#54bc3a', '#54bc6e', '#54bcbc', '#54f06e', '#6e3a88', '#6e5420', '#6e54f0', '#6ebc20', '#6ed654', '#6ed688', '#8820d6', '#883aa2', '#8854d6', '#a23abc', '#a26ebc', '#a26ef0', '#a28854', '#a2d6f0', '#bc54d6', '#d63a3a', '#d66e20', '#d66e54', '#d6bc88', '#f02054', '#f03a20', '#f03af0', '#f0543a', '#f0a26e', '#f0a2a2', '#883a3a', '#bc6e3a', '#bc3a54', '#a28820', '#6e54bc', '#a2546e', '#203aa2', '#20546e', '#2054a2', '#206e3a', '#2088a2', '#20a254', '#20a2bc', '#20bc6e', '#20bcd6', '#20d6bc', '#20f06e', '#20f0a2', '#5420d6', '#543aa2', '#5488bc', '#54a254', '#54a2a2', '#54d6bc', '#54f0a2', '#6e8820', '#6ea23a', '#6ebca2', '#6ebcf0', '#6ed6d6', '#88203a', '#88d63a', '#88d6a2', '#88f020', '#a254a2', '#d63a6e', '#d63abc', '#d6546e', '#d688d6', '#f020d6', '#f054d6', '#f06ed6']
def preview_cut_family(groups,descriptor,signature):
    # Proper rotations for stock. Full-body signatures are only a visual hint
    # (not proof of congruence). Unknown geometry always gets its own group.
    for i,(d,s) in enumerate(groups):
        if descriptor is not None and d is not None and saw_cut_equal(descriptor,d): return i
        if descriptor is None and d is None and signature is not None and s is not None and saw_preview_similar(signature,s): return i
    groups.append((descriptor,signature))
    return len(groups)-1

def preview_visual_equivalent(a,b):
    # Both sides with a unique, verified stock descriptor: use proper rotations.
    da,db=a['descriptors'],b['descriptors']
    if len(da)==1 and len(db)==1:
        if saw_cut_equal(da[0],db[0]): return True
        # When both have certified but different material names, do not claim
        # a common manufacturing reference. Same-body signatures remain visual.
    elif da and db:
        # Short bodies can admit several longitudinal axes. Only accept the
        # same candidate set, not just a single accidentally matching axis.
        if all(any(saw_cut_equal(x,y) for y in db) for x in da) and all(any(saw_cut_equal(y,x) for x in da) for y in db): return True
    if a['signature'] is not None and b['signature'] is not None:
        return saw_preview_similar(a['signature'],b['signature'])
    # Same confirmed reference is sufficient when a body lacks an independent
    # preview signature. Never equate unknown bodies by dimensions alone.
    return bool(a['tag'] and a['tag']==b['tag'])

def preview_visual_families(records):
    families=[]
    # Stable classification, complete-link to avoid chained tolerance drift.
    for r in sorted(records,key=lambda r:(not bool(r['tag']),r['name'])):
        group=next((g for g in families if all(preview_visual_equivalent(r,x) for x in g)),None)
        if group is None: families.append([r])
        else: group.append(r)
    return families

def preview_draw_body(graphics,body,color):
    rgb=tuple(bytes.fromhex(color[1:]))
    effect=adsk.fusion.CustomGraphicsSolidColorEffect.create(adsk.core.Color.create(*rgb,255))
    errors=[]
    # J93: use independent triangle meshes exclusively. A BRep graphic
    # can retain a face of a source body after native split/undo. Never
    # attach a diagnostic overlay to live BRep topology.
    for method in ('display','calculate'):
        g=None
        try:
            mesh=body.meshManager.displayMeshes.bestMesh if method=='display' else body.meshManager.createMeshCalculator().calculate()
            if mesh is None or not mesh.triangleCount: raise ValueError('Malla vacia')
            coords=list(mesh.nodeCoordinatesAsDouble); indices=list(mesh.nodeIndices)
            if not coords or len(coords)%3 or not indices or len(indices)%3 or min(indices)<0 or max(indices)>=len(coords)//3: raise ValueError('Malla no valida')
            box=body.boundingBox; lo=xyz(box.minPoint); hi=xyz(box.maxPoint)
            if any(min(coords[j::3])<lo[j]-.05 or max(coords[j::3])>hi[j]+.05 for j in range(3)): raise ValueError('Malla fuera del cuerpo')
            normals=list(mesh.normalVectorsAsDouble)
            if len(normals)==len(coords): normal_indices=indices
            else: normals=[]; normal_indices=[]
            g=graphics.addMesh(adsk.fusion.CustomGraphicsCoordinates.create(coords),indices,normals,normal_indices)
            if g is None: raise ValueError('Grafico no disponible')
            g.color=effect; g.isSelectable=False; g.depthPriority=2
            return 'mesh-'+method
        except Exception as exc:
            errors.append(diagnostic_error(exc))
            if g is not None:
                try: g.deleteMe()
                except Exception: pass
    raise RuntimeError(' / '.join(errors))

def shared_cut_groups(geometry,cuts):
    groups={}; tags={}; seq=0
    for label in sorted(geometry):
        expected=Counter()
        for c in cuts.get(label,[]): expected[float(c['mm'])]+=int(c['qty'])
        actual=Counter()
        for g in geometry[label]: actual[float(g['mm'])]+=int(g['qty'])
        for g in sorted(geometry[label],key=lambda g:g['ref']):
            mm=float(g['mm'])
            if expected[mm]!=actual[mm] or not expected[mm]: continue
            dims=sorted([g['widthMm'],g['heightMm']])
            nominal=re.match(r'^(\d+(?:[.,]\d+)?)\s*[x×]\s*(\d+(?:[.,]\d+)?)(?:\s*[x×]|\s|$)',label.strip(),re.I)
            if nominal and g['section']=='rect':
                d=sorted(float(x.replace(',','.')) for x in nominal.groups())
                if all(abs(a-b)<=.05 for a,b in zip(d,dims)): dims=d
            square=all(abs(e['angleDeg']-90)<.002 and abs(e['slopeY'])*g['widthMm']+abs(e['slopeZ'])*g['heightMm']<=.01 for e in (g['endA'],g['endB']))
            if square:
                whole=round(mm)
                key=(label,whole if abs(mm-whole)<=.010000001 else mm,'square',g['section'],tuple(dims))
            else:
                key=(label,mm,'oriented',g['section'],g['widthMm'],g['heightMm'],tuple(g['endA'][x] for x in ('offsetMm','slopeY','slopeZ','angleDeg')),tuple(g['endB'][x] for x in ('offsetMm','slopeY','slopeZ','angleDeg')))
            if key not in groups:
                groups[key]=('T%02d'%(seq+1),CUT_GROUP_PALETTE[seq] if seq<len(CUT_GROUP_PALETTE) else None);seq+=1
            tags[(label,g['ref'])]=groups[key]
    return tags

def manufacturing_geometry(rows,descriptors,cuts,locations=None):
    """Optional manufacturing metadata, independent from purchasing quantities.

    Frame: x longitudinal, y/z transverse, right handed; centre of stock
    envelope is origin. End plane x = offsetMm + slopeY*y + slopeZ*z.
    Angle convention: 90 degrees is a square cut. No shared-cut optimization.
    """
    grouped=defaultdict(list)
    for material,name,kind,length in sorted(rows,key=lambda r:(r[0]['name'],r[1],float(r[3]))):
        label=material['name']; d=descriptors.get(name)
        if label not in cuts or not d or not kind.startswith('Recto') or 'candidata' in kind: continue
        mm=float(length)
        if isinstance(d,list):
            candidates=[x for x in d if abs(x[1][0]*10-mm)<=.021 and matching(material,x[0],x[1][1]*10,x[1][2]*10)]
            if not candidates or any(not saw_cut_equal(candidates[0],x) for x in candidates[1:]): continue
            d=candidates[0]
        section,(length_cm,w,h),caps=d
        if abs(length_cm*10-mm)>.021 or not matching(material,section,w*10,h*10): continue
        if not all(math.isfinite(v) for cap in caps for v in cap): continue
        group=next((g for g in grouped[label] if g['mm']==mm and saw_cut_equal(g['_descriptor'],d)),None)
        if group is None:
            def end(cap):
                x,y,z=cap
                return {'offsetMm':round(x*10,3),'slopeY':round(y,6),'slopeZ':round(z,6),'angleDeg':round(90-math.degrees(math.atan(math.hypot(y,z))),3)}
            group={'ref':'P%03d'%(len(grouped[label])+1),'mm':mm,'qty':0,'section':section,'widthMm':round(w*10,3),'heightMm':round(h*10,3),'endA':end(caps[0]),'endB':end(caps[1]),'_descriptor':d,'_names':[]}
            grouped[label].append(group)
        group['qty']+=1
        group['_names'].append(name)
    result={}
    for label,groups in grouped.items():
        available=Counter({float(c['mm']):c['qty'] for c in cuts[label]})
        used=Counter()
        for g in groups: used[g['mm']]+=g['qty']
        if any(q>available[mm] for mm,q in used.items()): continue
        result[label]=[{k:v for k,v in g.items() if k not in ('_descriptor','_names')} for g in groups]
        if locations is not None:
            for g in groups:
                for name in g['_names']:
                    target=(label,g['ref'])
                    if name in locations and locations[name]!=target: locations[name]=None
                    else: locations[name]=target
    return result

def assembly_length_locations(rows,bodies,cuts,verified,locations):
    # Link only uniquely named, independently visible bodies to their exact
    # approved recipe length. Never claim a cut plane from this association.
    by_name=defaultdict(list)
    for body,entry in bodies: by_name[entry.get('body')].append((body,entry))
    counts=Counter(name for _,name,_,_ in rows)
    available={(label,float(c['mm'])):c['qty'] for label,cs in cuts.items() for c in cs}
    geometric={(label,float(g['mm'])) for label,gs in verified.items() for g in gs}
    pending=defaultdict(list)
    for material,name,kind,length in rows:
        label=material['name']; mm=float(length); key=(label,mm)
        if key not in available or key in geometric or name in locations or counts[name]!=1 or len(by_name[name])!=1: continue
        body,entry=by_name[name][0]
        try:
            if not body.isSolid or body.isSheetMetal or body.lumps.count!=1: continue
            if entry.get('errors') or entry.get('face_errors') or entry.get('special_piece'): continue
            # A unique body associated with exactly one accepted recipe row is
            # a positional link, even when bent or too short for cap recognition.
            pending[key].append(name)
        except Exception: continue
    valid={}
    for (label,mm),names in pending.items():
        if len(names)!=available[(label,mm)]: continue
        tag='L'+format(mm,'.12g'); target=(label,tag)
        valid[target]=len(names)
        for name in names: locations[name]=target
    return valid

def assembly_preview(bodies,locations,verified,positional=None):
    """Compact isometric stock-envelope illustration, not a fabrication model.

    Use actual occurrence-context OBBs of visible solid bodies. Exact verified
    material/ref matches are colored by LDH; unsupported bodies stay neutral.
    No image files, tessellation blobs, document edits or additional cloud writes.
    """
    if not locations or not bodies or len(bodies)>250: return None
    positional=positional or {}
    materials=sorted(set(verified)|{label for label,_ in positional})
    if len(materials)>150: return None
    lookup={name:i for i,name in enumerate(materials)}
    valid={(name,g['ref']):g['qty'] for name,groups in verified.items() for g in groups}
    valid.update(positional)
    def hull(points):
        pts=sorted(set(points))
        if len(pts)<3: return []
        def cross(o,a,b): return (a[0]-o[0])*(b[1]-o[1])-(a[1]-o[1])*(b[0]-o[0])
        lo=[]; hi=[]
        for p in pts:
            while len(lo)>=2 and cross(lo[-2],lo[-1],p)<=1e-10: lo.pop()
            lo.append(p)
        for p in reversed(pts):
            while len(hi)>=2 and cross(hi[-2],hi[-1],p)<=1e-10: hi.pop()
            hi.append(p)
        return lo[:-1]+hi[:-1]
    rows=[]
    for body,entry in bodies:
        try:
            if not body.isSolid: continue
            center,axes,dims=saw_geometry(body)
            if not all(math.isfinite(x) and x>0 for x in dims): continue
            corners=[]
            for i in (-1,1):
                for j in (-1,1):
                    for k in (-1,1):
                        p=tuple(center[t]+sum(sign*dims[a]*axes[a][t]/2 for a,sign in enumerate((i,j,k))) for t in range(3))
                        corners.append(((p[0]-p[1])/math.sqrt(2),(p[0]+p[1]-2*p[2])/math.sqrt(6)))
            poly=hull(corners)
            if len(poly)<3 or len(poly)>8: continue
            target=locations.get(entry.get('body'))
            if target not in valid: target=None
            rows.append((sum(center),target,poly))
        except Exception:
            continue
    if not rows: return None
    counts=Counter(target for _,target,_ in rows if target is not None)
    pts=[p for _,_,poly in rows for p in poly]
    x0=min(p[0] for p in pts); x1=max(p[0] for p in pts)
    y0=min(p[1] for p in pts); y1=max(p[1] for p in pts)
    span=max(x1-x0,y1-y0)
    if not math.isfinite(span) or span<=1e-9: return None
    scale=940/span; ox=500-(x0+x1)*scale/2; oy=500-(y0+y1)*scale/2
    parts=[]; mapped=0
    for _,target,poly in sorted(rows,key=lambda row:row[0]):
        if target is not None and counts[target]==valid[target]:
            tag=[lookup[target[0]],target[1]]; mapped+=1
        else: tag=[-1,'']
        coords=[]
        for x,y in poly: coords.extend((max(0,min(1000,round(x*scale+ox))),max(0,min(1000,round(y*scale+oy)))))
        parts.append(tag+coords)
    if not mapped: return None
    result={'v':2,'materials':materials,'parts':parts}
    if len(json.dumps(result,ensure_ascii=False,separators=(',',':')).encode('utf-8'))>16000: return None
    return result

def saw_same(mgr,a,b,detail=None):
    if detail is None: detail={}
    da=saw_stock_descriptor(a); db=saw_stock_descriptor(b)
    detail.update(stock_a=da,stock_b=db)
    if da is not None and db is not None:
        same=saw_cut_equal(da,db)
        detail['reason']='mismo perfil y cortes, taladros ignorados' if same else 'perfil o planos de corte distintos'
        return same
    # Never let drill volume decide identity, even when a descriptor is missing.
    detail['reason']='geometria de corte no reconocida; familia no verificada'
    raise RuntimeError(detail['reason'])

def saw_same_solid(mgr,a,b,detail=None):
    # Proper rotations, solid overlap, explicit small axial allowance for
    # Sierra's virtual slot. Numerical uncertainty is not a new family.
    import itertools
    if detail is None: detail={}
    va=saw_precise_volume(a); vb=saw_precise_volume(b)
    ca,aa,da=saw_geometry(a); cb,ab,db=saw_geometry(b)
    detail.update(dimensions_a_mm=sorted([x*10 for x in da],reverse=True),dimensions_b_mm=sorted([x*10 for x in db],reverse=True),volume_a_cm3=va,volume_b_cm3=vb)
    limit=saw_compare_limits(da,db,va,vb)
    if limit is None:
        detail['reason']='dimensiones distintas'; return False
    detail['allowed_loss_cm3']=limit
    if abs(va-vb)>limit:
        detail['reason']='volumen distinto'; return False
    best=None; attempts=0; solved=0; errors=[]
    for perm in itertools.permutations(range(3)):
        if any(abs(da[i]-db[perm[i]])>(_SAW_AXIAL_TOL_CM if da[i]>=max(da)-_SAW_TRANSVERSE_TOL_CM and db[perm[i]]>=max(db)-_SAW_TRANSVERSE_TOL_CM else _SAW_TRANSVERSE_TOL_CM) for i in range(3)): continue
        for signs in itertools.product((-1,1),repeat=3):
            target=[knife_scale(ab[perm[i]],signs[i]) for i in range(3)]
            if knife_dot(knife_cross(target[0],target[1]),target[2])<.99: continue
            attempts+=1
            try:
                rot=[[sum(target[k][i]*aa[k][j] for k in range(3)) for j in range(3)] for i in range(3)]
                mat=adsk.core.Matrix3D.create()
                for i in range(3):
                    for j in range(3): mat.setCell(i,j,rot[i][j])
                    mat.setCell(i,3,cb[i]-sum(rot[i][j]*ca[j] for j in range(3)))
                x=mgr.copy(a); y=mgr.copy(b)
                if x is None or y is None or not mgr.transform(x,mat):
                    errors.append('transformacion no resuelta'); continue
                if not mgr.booleanOperation(x,y,adsk.fusion.BooleanTypes.IntersectionBooleanType):
                    errors.append('interseccion no resuelta'); continue
                solved+=1
                overlap=saw_precise_volume(x)
                loss=max(abs(va-overlap),abs(vb-overlap))
                if best is None or loss<best: best=loss
                if loss<=limit:
                    detail.update(reason='coincidencia solida',best_loss_cm3=best,attempts=attempts,solved=solved)
                    return True
            except Exception as exc: errors.append(diagnostic_error(exc))
    detail.update(reason='solidos distintos' if solved else 'comparacion no resuelta',best_loss_cm3=best,attempts=attempts,solved=solved,errors=errors[:8])
    if not solved: raise RuntimeError('No se pudo verificar la coincidencia geometrica')
    return False

# Only documents created by Sierra in this add-in session may be edited in place.
_saw_aux_docs=[]

def saw_aux_state(doc):
    for saved,state in _saw_aux_docs:
        try:
            if saved.isValid and saved==doc: return state
        except Exception: pass
    return None

def saw_rgb(body):
    try:
        color=body.appearance.color
        return (int(color.red),int(color.green),int(color.blue))
    except Exception: return (125,130,136)

def saw_remainder(bodies,complete=False):
    # A disproportionately large body is a provisional remainder, not a certified piece.
    if complete or not bodies: return None
    ordered=sorted(bodies,key=lambda b:b.volume,reverse=True)
    if len(ordered)==1 or ordered[0].volume>1.5*ordered[1].volume: return ordered[0]
    return None

def saw_rectangular_envelope(body):
    # A straight rectangular member may have mitred ends, holes or shallow
    # separation scars. Require four long outer supporting faces in the same
    # oriented stock envelope, not an exact six-face solid or perfect volume.
    center,axes,dims=saw_geometry(body)
    order=sorted(range(3),key=lambda i:dims[i],reverse=True)
    k,i,j=order; length,w,h=(dims[x] for x in order)
    if h<=0 or length<1.5*w: return False
    if saw_precise_volume(body)<.55*length*w*h: return False
    support={(i,-1):0.,(i,1):0.,(j,-1):0.,(j,1):0.}
    for face in body.faces:
        plane=adsk.core.Plane.cast(face.geometry)
        if plane is None: continue
        normal=knife_unit(knife_xyz(plane.normal))
        point=knife_xyz(face.pointOnFace)
        for side in (i,j):
            if abs(knife_dot(normal,axes[side]))<.99999: continue
            offset=knife_dot(knife_sub(point,center),axes[side])
            sign=1 if offset>=0 else -1
            if abs(abs(offset)-dims[side]/2)<=.002:
                support[(side,sign)]+=face.area
    return all(area>=.55*length*dims[j if side==i else i] for (side,sign),area in support.items())

def saw_individual_bar(app,body):
    # Conservative admission: a connected solid is not necessarily one bar.
    # Verify a single stock envelope and check that no material extends outside it.
    if not body.isSolid or body.lumps.count!=1: return False
    if body.isSheetMetal: return False
    if geometry(body) or saw_rectangular_envelope(body): return True
    details=[]; round_visual={}
    rectangular_candidates(body,details=details,discover=True)
    details=profile_registry(details)
    rounds,_,_=face_evidence(app,body,round_visual)
    if len(details)+sum(rounds.values())==1:
        mgr=adsk.fusion.TemporaryBRepManager.get()
        if details:
            tool=temporary_profile(mgr,details[0])
        else:
            dia,segs=next(iter(round_visual.items())); p,q=segs[0]
            tool=mgr.createCylinderOrCone(adsk.core.Point3D.create(*(x/10 for x in p)),dia/20,adsk.core.Point3D.create(*(x/10 for x in q)),dia/20)
        if tool is not None:
            inter=knife_intersect(mgr,body,tool)
            if abs(inter.volume-body.volume)<=max(1e-7,body.volume*1e-6): return True
    # Bent or branched stock remains pending; only straight bars are eligible.
    return False


def saw_is_family_appearance(appearance):
    return appearance is not None and bool(re.match(r'^LDH (?:pieza \d+|resto pendiente)(?: |$)',appearance.name))

def saw_managed_body(body):
    return saw_piece_index(body) is not None or saw_is_family_appearance(body.appearance)

def saw_original_appearance(design,body):
    attr=body.attributes.itemByName('LDHconnect','sierra_original_appearance')
    if attr is not None:
        if attr.value=='MATERIAL': return None
        for appearance in design.appearances:
            if appearance.id==attr.value and not saw_is_family_appearance(appearance): return appearance
    if not saw_is_family_appearance(body.appearance): return body.appearance
    return None

def saw_remember_original(body,appearance):
    if body.attributes.itemByName('LDHconnect','sierra_original_appearance') is None:
        body.attributes.add('LDHconnect','sierra_original_appearance',appearance.id if appearance is not None and not saw_is_family_appearance(appearance) else 'MATERIAL')

def saw_restore_pending(body,appearance=None):
    if saw_is_family_appearance(appearance): appearance=None
    for face in body.faces:
        if saw_is_family_appearance(face.appearance) and face.appearanceSourceType in (adsk.core.AppearanceSourceTypes.OverrideAppearanceSource, adsk.core.AppearanceSourceTypes.FaceAppearanceSource):
            face.appearance=None
    if saw_is_family_appearance(body.appearance): body.appearance=appearance
    elif appearance is not None and (body.appearance is None or body.appearance.id!=appearance.id): body.appearance=appearance
    if saw_is_family_appearance(body.appearance): raise RuntimeError('Apariencia pendiente no restaurada')
    if any(saw_is_family_appearance(f.appearance) for f in body.faces): raise RuntimeError('Cara pendiente conserva color de familia')
    if saw_piece_index(body) is not None: saw_set_family(body,None)
    # Never overwrite the original model name when classification is pending.

def saw_read_origin(body):
    try:
        attr=body.attributes.itemByName('LDHconnect','sierra_origin_v1')
        data=json.loads(attr.value) if attr is not None else None
        if isinstance(data,dict) and data.get('id') and data.get('name'):
            return {'id':str(data['id']),'name':str(data['name'])}
    except Exception: pass
    return None

def saw_source_origin(body):
    import uuid
    return saw_read_origin(body) or {'id':uuid.uuid4().hex,'name':str(body.name)}

def saw_set_origin(body,origin):
    body.attributes.add('LDHconnect','sierra_origin_v1',json.dumps(origin,ensure_ascii=False,separators=(',',':')))
    if saw_read_origin(body)!=origin: raise RuntimeError('No se pudo conservar procedencia de '+str(body.name))

def saw_changed_children(root,other_bodies,origin):
    # Only the target of this individual feature may have changed. Never use
    # proximity, equal dimensions, or the name to infer the source of a child.
    current=saw_bodies(root)
    if any(not old.isValid or not any(old==b for b in current) for old in other_bodies):
        raise RuntimeError('Procedencia no verificable: otro cuerpo cambio; se detiene por seguridad.')
    children=[b for b in current if not any(b==old for old in other_bodies)]
    if not children: raise RuntimeError('Procedencia no verificable: sin descendientes; se detiene por seguridad.')
    occupied={b.name for b in current if not any(b==x for x in children)}
    # Keep unique existing numbers when re-cutting a descendant, assign new
    # numbers to the additional pieces. The origin UUID remains identical.
    next_number=1
    for b in children:
        saw_set_origin(b,origin)
        while True:
            name='%s_P%03d'%(origin['name'],next_number); next_number+=1
            if name not in occupied: break
        b.name=name
        occupied.add(name)
    return children

def saw_set_family(body,index):
    body.attributes.add('LDHconnect','sierra_family_v1',str(index) if index is not None else '')

def saw_piece_index(body):
    try:
        attr=body.attributes.itemByName('LDHconnect','sierra_family_v1')
        if attr is not None: return int(attr.value) if attr.value.isdigit() else None
    except Exception: pass
    match=re.match(r'^LDH P(\d+)-\d+$',body.name)
    return int(match.group(1))-1 if match else None


# J32: deterministic distinct colours, shared by preview and final appearances.
_saw_palette=[(42,112,215),(24,165,102),(194,62,151),(222,120,28),(118,83,205),(20,160,180),(207,67,65)]
_saw_candidates=[(r,g,b) for r in range(32,241,26) for g in range(32,241,26) for b in range(32,241,26) if max(r,g,b)-min(r,g,b)>=65 and 55<=.2126*r+.7152*g+.0722*b<=205]
def saw_palette_rgb(idx):
    if idx<0: raise ValueError('Indice de color no valido.')
    while len(_saw_palette)<=idx:
        used=set(_saw_palette)
        candidates=[c for c in _saw_candidates if c not in used]
        if not candidates: raise ValueError('Paleta SIERRA agotada; no se reutilizan colores.')
        def distance(c,d):
            return 2*(c[0]-d[0])**2+4*(c[1]-d[1])**2+3*(c[2]-d[2])**2
        _saw_palette.append(max(candidates,key=lambda c:min(distance(c,d) for d in _saw_palette+[(151,128,172),(125,130,136)])))
    return _saw_palette[idx]

def saw_verified_index(mgr,body,reps,logs,report=None,descriptor=None,rep_descriptors=None):
    uncertain=[]
    for i,rep in sorted(reps.items()):
        detail={'body':body.name,'reference':rep.name,'family':i+1}
        try:
            if descriptor is not None and rep_descriptors is not None and rep_descriptors.get(i) is not None:
                other=rep_descriptors[i]
                detail.update(stock_a=descriptor,stock_b=other)
                same=saw_cut_equal(descriptor,other)
                detail['reason']='mismo perfil y cortes, taladros ignorados' if same else 'perfil o planos de corte distintos'
            else:
                # Both candidates have already passed the independent-bar test.
                # A missing stock descriptor must not force a common colour or
                # leave a valid bar unclassified: verify the solid itself.
                same=saw_same_solid(mgr,body,rep,detail)
            detail['same']=same
            if same: return i
        except Exception as exc:
            detail['error']=diagnostic_error(exc)
            uncertain.append(detail['error'])
            logs.append('Comparacion no concluyente: '+detail['error'])
        finally:
            if report is not None: report.append(detail)
    if uncertain: raise RuntimeError('Familia no verificada: '+uncertain[0])
    return None

def saw_color(design,body,idx,cache,neutral=(125,130,136)):
    if idx not in cache:
        rgb=neutral if idx<0 else saw_palette_rgb(idx)
        name='LDH resto pendiente' if idx<0 else 'LDH pieza %03d'%(idx+1)
        # Use the Autodesk generic opaque appearance, not an inherited metal finish.
        appearance=design.appearances.itemByName(name+' J37')
        if appearance is None:
            lib=adsk.core.Application.get().materialLibraries.itemById('BA5EE55E-9982-449B-9D66-9F036540E140')
            base=lib.appearances.itemById('Prism-129') if lib is not None else None
            if base is not None:
                appearance=design.appearances.addByCopy(base,name+' J37')
            else:
                appearance=design.appearances.add(name+' J37')
        if appearance is None: raise RuntimeError('Fusion no creo la apariencia '+name)
        wanted=adsk.core.Color.create(*rgb,255)
        prop=appearance.appearanceProperties.itemById('opaque_albedo')
        if prop is not None:
            prop.value=wanted
            c=prop.value
        else:
            appearance.color=wanted
            c=appearance.color
        if max(abs(int(getattr(c,k))-v) for k,v in zip(('red','green','blue'),rgb))>3:
            raise RuntimeError('Fusion no conservo el color solicitado: '+name)
        cache[idx]=appearance
    app=cache[idx]
    saw_apply_uniform_appearance(body,app)

def saw_apply_uniform_appearance(body,app):
    # J30: remove face overrides, rather than adding new face overrides.
    # The body is the sole source of the piece color.
    failures=[]
    for face in body.faces:
        try:
            face.appearance=None
        except Exception as exc: failures.append(diagnostic_error(exc))
    body.appearance=app
    for face in body.faces:
        try:
            if face.appearanceSourceType in (adsk.core.AppearanceSourceTypes.OverrideAppearanceSource, adsk.core.AppearanceSourceTypes.FaceAppearanceSource):
                failures.append('cara conserva apariencia individual')
            elif face.appearance is None or face.appearance.id!=app.id:
                failures.append('cara no hereda apariencia del cuerpo')
        except Exception as exc: failures.append(diagnostic_error(exc))
    if body.appearance is None or body.appearance.id!=app.id or failures:
        raise RuntimeError('Color no verificado en %s: %s'%(body.name,', '.join(failures[:3])))

def saw_reclassify_all(app,design,root,mgr,origins=(),logs=None,report=None):
    if logs is None: logs=[]
    bodies=saw_bodies(root)
    if report is None: report={}
    report.clear(); report.update(bodies=[],comparisons=[],errors=[])
    reps={}; rep_descriptors={}; counts={}; cache={}; pieces=[]; assignments=[]; errors=[]; pending=0
    started=time.perf_counter()
    candidates=[]; entries=[]
    for body in bodies:
        row={"before":body.name,"origin":saw_read_origin(body)}; entries.append((body,row)); report["bodies"].append(row)
        try:
            _,_,dims=saw_geometry(body)
            row.update(dimensions_mm=sorted([d*10 for d in dims],reverse=True),volume_cm3=saw_precise_volume(body),lumps=body.lumps.count)
            original=saw_original_appearance(design,body)
            if original is None and origins and not saw_managed_body(body):
                original=body.appearance
            saw_remember_original(body,original)
            individual=saw_individual_bar(app,body)
            row["individual"]=bool(individual)
            if individual: candidates.append((body,original))
            else:
                pending+=1
                saw_restore_pending(body,original)
        except Exception as exc:
            errors.append(body.name+': '+diagnostic_error(exc))
            try: saw_restore_pending(body,saw_original_appearance(design,body))
            except Exception as restore_exc: errors.append(diagnostic_error(restore_exc))
    # Match physical solids, not names, cached IDs or appearances. Rebuild all families.
    candidates.sort(key=lambda pair:(saw_piece_index(pair[0]) is None,saw_piece_index(pair[0]) or 0,pair[0].name))
    for body,original in candidates:
        try:
            descriptor=saw_stock_descriptor(body)
            idx=saw_verified_index(mgr,body,reps,logs,report["comparisons"],descriptor,rep_descriptors)
            if idx is None:
                idx=len(reps); reps[idx]=body; rep_descriptors[idx]=descriptor
            saw_color(design,body,idx,cache)
            counts[idx]=counts.get(idx,0)+1
            saw_set_family(body,idx); pieces.append(body); assignments.append((body,idx))
        except Exception as exc:
            errors.append(body.name+': '+diagnostic_error(exc))
            try: saw_restore_pending(body,original)
            except Exception as restore_exc: errors.append(diagnostic_error(restore_exc))
    observed={}
    for body,idx in assignments:
        try:
            appearance=body.appearance
            prop=appearance.appearanceProperties.itemById('opaque_albedo')
            c=prop.value if prop is not None else appearance.color
            rgb=tuple(int(getattr(c,k)) for k in ('red','green','blue'))
            if rgb in observed and observed[rgb]!=idx: raise RuntimeError('Dos familias comparten RGB')
            if max(abs(x-y) for x,y in zip(rgb,saw_palette_rgb(idx)))>3: raise RuntimeError('RGB distinto del asignado')
            observed[rgb]=idx
        except Exception as exc: errors.append(body.name+': '+diagnostic_error(exc))
    for body,row in entries:
        try:
            appearance=body.appearance
            row.update(after=body.name,family=next((idx+1 for candidate,idx in assignments if candidate==body),None),appearance=appearance.name if appearance else None)
            if appearance:
                prop=appearance.appearanceProperties.itemById('opaque_albedo')
                color=prop.value if prop is not None else appearance.color
                row['rgb']=[int(getattr(color,k)) for k in ('red','green','blue')]
        except Exception as exc: row['appearance_read_error']=diagnostic_error(exc)
    report['errors']=list(errors)
    report['summary']={'bars':len(pieces),'families':len(counts),'pending':pending,'seconds':round(time.perf_counter()-started,3)}
    return pieces,[counts[i] for i in sorted(counts)],pending,errors


def saw_frame_from_selection(edge_pairs, points):
    # Keep the J14 finite rectangular blade and its proven cut path.
    if len(edge_pairs)==2 and not points:
        return knife_frame(*edge_pairs[0],*edge_pairs[1])
    if len(edge_pairs)!=1 or len(points) not in (1,2):
        raise ValueError('Selecciona dos aristas, o una arista y uno o dos vertices.')
    a,b=edge_pairs[0]
    if len(points)==2:
        return knife_frame(a,b,*points)
    u=knife_unit(knife_sub(b,a))
    delta=knife_sub(points[0],a)
    offset=knife_sub(delta,knife_scale(u,knife_dot(delta,u)))
    length=math.sqrt(knife_dot(knife_sub(b,a),knife_sub(b,a)))
    along=knife_dot(delta,u)
    if along < -.01 or along > length+.01:
        raise ValueError('El vertice debe quedar frente a la arista, dentro de su longitud.')
    return knife_frame(a,b,knife_add(a,offset),knife_add(b,offset))

def saw_planar_frame(origin, normal, points, direction=None):
    n=knife_unit(normal)
    if direction is None:
        axis=min(((1.,0.,0.),(0.,1.,0.),(0.,0.,1.)),key=lambda x:abs(knife_dot(x,n)))
        direction=axis
    u=knife_unit(knife_sub(direction,knife_scale(n,knife_dot(direction,n))))
    v=knife_unit(knife_cross(n,u))
    coords=[(knife_dot(knife_sub(p,origin),u),knife_dot(knife_sub(p,origin),v)) for p in points]
    if not coords: raise ValueError('No hay limites geometricos para la sierra.')
    x0=min(x for x,y in coords); x1=max(x for x,y in coords)
    y0=min(y for x,y in coords); y1=max(y for x,y in coords)
    if min(x1-x0,y1-y0)<.0001: raise ValueError('La superficie de corte no tiene area suficiente.')
    c=knife_add(origin,knife_add(knife_scale(u,(x0+x1)/2),knife_scale(v,(y0+y1)/2)))
    return c,u,v,n,x1-x0,y1-y0

def saw_preview_signature(lump):
    # Rotation/translation invariant descriptor; provisional, not a proof of congruence.
    pts=[knife_xyz(v.geometry) for v in lump.vertices]
    if len(pts)>400 or not pts: return None
    distances=sorted(math.sqrt(knife_dot(knife_sub(a,b),knife_sub(a,b))) for i,a in enumerate(pts) for b in pts[i+1:])
    areas=sorted(f.area for f in lump.faces)
    return (lump.volume, len(pts), areas, distances)

def saw_preview_similar(a,b):
    if a is None or b is None or a[1]!=b[1] or len(a[2])!=len(b[2]) or len(a[3])!=len(b[3]): return False
    if abs(a[0]-b[0])>max(.0001,max(a[0],b[0])*.0001): return False
    return all(abs(x-y)<=max(.0001,max(abs(x),abs(y))*.0001) for x,y in zip(a[2],b[2])) and all(abs(x-y)<=.002 for x,y in zip(a[3],b[3]))

def saw_extend_frame(frame,extents):
    c,u,v,n,l,w=frame
    left,right,down,up=extents
    if any(not math.isfinite(x) for x in extents): raise ValueError('Extension no valida.')
    length=l+left+right; width=w+down+up
    if min(length,width)<.01-1e-9: raise ValueError('La sierra debe conservar al menos 0.1 mm por lado.')
    c=knife_add(c,knife_add(knife_scale(u,(right-left)/2),knife_scale(v,(up-down)/2)))
    return c,u,v,n,length,width

# J56: local through-picking without changing the viewport or body opacity.
# Never change real body opacity, material, visibility or camera.
_saw_display_sessions=[]

def saw_verified_extended_plane(mgr,body,frame,local_result,logs):
    """Permit an extended face only after testing the bounded and complete plane.
    All boolean operations here are on temporary copies. No model changes.
    A failure or numerical uncertainty always retains the bounded blade.
    """
    try:
        if not local_result or not local_result.isTemporary or not local_result.isSolid:
            return False
        before_lumps=body.lumps.count
        local_lumps=local_result.lumps.count
        if local_lumps<=before_lumps:
            return False  # Intentional local/partial cuts must remain local.
        c,u,v,n,l,w=frame
        box=body.boundingBox
        lo=knife_xyz(box.minPoint); hi=knife_xyz(box.maxPoint)
        corners=[(x,y,z) for x in (lo[0],hi[0]) for y in (lo[1],hi[1]) for z in (lo[2],hi[2])]
        full_l=max(l,2*max(abs(knife_dot(knife_sub(p,c),u)) for p in corners)+.02)
        full_w=max(w,2*max(abs(knife_dot(knife_sub(p,c),v)) for p in corners)+.02)
        full=mgr.copy(body)
        if full is None or not full.isTemporary: return False
        tool=knife_box(mgr,c,u,v,full_l,full_w,.001)
        if not mgr.booleanOperation(full,tool,adsk.fusion.BooleanTypes.DifferenceBooleanType): return False
        if not full.isSolid or full.lumps.count!=local_lumps: return False
        # As the bounded blade lies inside the complete blade, a nonzero
        # difference would mean extending the cut removes additional material.
        local_vol=saw_precise_volume(local_result); full_vol=saw_precise_volume(full)
        tolerance=1e-8  # cm^3; fail closed if the kernel cannot match closely.
        if not all(math.isfinite(x) and x>0 for x in (local_vol,full_vol)): return False
        if abs(local_vol-full_vol)>tolerance: return False
        # Match separated lump volumes too, not just aggregate volume/count.
        a=sorted(float(x.volume) for x in local_result.lumps)
        b=sorted(float(x.volume) for x in full.lumps)
        if len(a)!=len(b) or any(not math.isfinite(x) or not math.isfinite(y) or abs(x-y)>tolerance for x,y in zip(a,b)): return False
        return True
    except Exception as exc:
        logs.append('Plano extendido no verificado: '+diagnostic_error(exc))
        return False


def saw_surface_inventory(root):
    # Diagnostic only: do not hide/delete unknown user surfaces.
    rows=[]
    for i in range(root.bRepBodies.count):
        try:
            body=root.bRepBodies.item(i)
            if body.isSolid: continue
            box=body.boundingBox
            rows.append({'name':body.name,'aux_sierra':saw_is_aux_surface(body),
                         'visible':bool(body.isVisible),'lightbulb':bool(body.isLightBulbOn),
                         'faces':body.faces.count,'min_cm':knife_xyz(box.minPoint),
                         'max_cm':knife_xyz(box.maxPoint)})
        except Exception as exc: rows.append({'error':diagnostic_error(exc)})
    return rows


class SawBatch(KnifeSession):
    def __init__(self,command,app):
        self.app=app; self.command=command; self.doc=app.activeDocument
        self.design=adsk.fusion.Design.cast(app.activeProduct)
        if self.design is None: raise ValueError('Abre un diseno 3D de prueba.')
        self.root=self.design.rootComponent
        self.graphics=None; self.source=None; self.parts=[]; self.records=[]; self.events=[]; self.busy=False
        self.mgr=adsk.fusion.TemporaryBRepManager.get(); self.pending_frame=None; self.hidden_source=False
        self.sources=[]; self.base_frame=None; self.checked=None; self.preview_parts=[]; self.preview_error=None; self.finished=False; self.result_summary=None; self.reopen=False; self.closing=False
        self.through_picker=None
        self._j95_cut_started=False; self._j95_refresh_bodies=[]
        self._j60_preview_prefix=(); self._j60_preview_cache=[]; self._j60_registry=None
        self.aux_state=saw_aux_state(self.doc)
        if self.aux_state is None:
            self.aux_state={'neutral':(125,130,136),'pieces':[],'last':'','mode':0,'scope':100}
            _saw_aux_docs.append((self.doc,self.aux_state))
        i=command.commandInputs
        command.okButtonText='CORTAR'; command.cancelButtonText='Cerrar'; command.isExecutedWhenPreEmpted=False
        i.addTextBoxCommandInput('knife_help','','Selecciona cuerpo y geometria. MARCAR guarda cada sierra; CORTAR ejecuta todas las marcas y reactiva SIERRA. Modifica el documento abierto sin borrar el historial.',4,True)
        self.body_input=i.addSelectionInput('saw_body','Cuerpos a cortar','Selecciona uno o varios cuerpos solidos del componente raiz')
        self.body_input.addSelectionFilter('SolidBodies'); self.body_input.setSelectionLimits(0,0)
        self.edges=i.addSelectionInput('knife_edges','Geometria','Pasa el cursor por vertices, aristas o caras; selecciona la geometria de corte')
        self.configure_filters()
        self.handles=[]
        for k,label in enumerate(('Izquierda','Derecha','Abajo','Arriba')):
            h=i.addDistanceValueCommandInput('saw_extent_'+str(k),label,adsk.core.ValueInput.createByReal(0))
            h.hasMinimumValue=False
            h.isVisible=False; self.handles.append(h)

        self.status=i.addTextBoxCommandInput('knife_status','Estado',self.aux_state.get('last') or 'Selecciona el cuerpo a cortar.',6,True)
        i.addBoolValueInput('saw_mark','Marcar corte',False,'',False)
        self.undo_input=i.addBoolValueInput('saw_undo','Deshacer ultimo corte marcado',False,'',False)
        self.undo_input.isEnabled=False
        i.addBoolValueInput('saw_reclassify','Revisar colores',False,'',False)
        i.addBoolValueInput('saw_clean_view','Limpiar vista',False,'',False)
        i.addBoolValueInput('saw_report','Informe general SIERRA',False,'',False)
        command.setDialogInitialSize(360,435)
        _saw_display_sessions.append(self)
    def close_display(self):
        if self.through_picker is not None:
            self.through_picker.close()
        if self in _saw_display_sessions:
            _saw_display_sessions.remove(self)
    def reclassify(self):
        self.clear()
        report={}
        pieces,groups,pending,errors=saw_reclassify_all(self.app,self.design,self.root,self.mgr,logs=self.events,report=report)
        self.aux_state['color_report']=report
        self.aux_state['pieces']=pieces
        message='%d barras, %d familias, %d cuerpos pendientes.'%(len(pieces),len(groups),pending)
        if errors: message+=' No verificado: '+errors[0]
        self.aux_state['last']=message
        self.say(message)
        self.refresh()
    def configure_filters(self):
        self.edges.clearSelectionFilter()
        for kind in ('Vertices','LinearEdges','PlanarFaces','ConstructionPlanes'):
            self.edges.addSelectionFilter(kind)
        self.edges.setSelectionLimits(0,3)
    def selected_bodies(self):
        return [adsk.fusion.BRepBody.cast(self.body_input.selection(j).entity) for j in range(self.body_input.selectionCount)]
    def valid_body(self,b):
        return b is not None and b.isValid and b.isSolid and not b.assemblyContext and b.parentComponent==self.root
    def raw_frame(self):
        body=self.source
        if body is None: raise ValueError('Selecciona primero el cuerpo a cortar.')
        if body is None or not body.isValid or not body.isSolid or body.assemblyContext or body.parentComponent!=self.root:
            raise ValueError('Selecciona un cuerpo solido del componente raiz.')
        self.source=body
        entities=[self.edges.selection(j).entity for j in range(self.edges.selectionCount)]
        if not entities: raise ValueError('Selecciona una cara, dos aristas, arista y vertices, o tres vertices.')
        planar=[e for e in entities if adsk.fusion.BRepFace.cast(e) is not None or adsk.fusion.ConstructionPlane.cast(e) is not None]
        if not planar:
            es=[]; pts=[]
            for entity in entities:
                e=adsk.fusion.BRepEdge.cast(entity)
                if e is not None:
                    if e.assemblyContext or e.body.parentComponent!=self.root or adsk.core.Line3D.cast(e.geometry) is None:
                        raise ValueError('Selecciona aristas rectas del componente raiz.')
                    es.append(tuple(knife_xyz(v.geometry) for v in (e.startVertex,e.endVertex)))
                else:
                    v=adsk.fusion.BRepVertex.cast(entity)
                    if v is None or v.assemblyContext or v.body.parentComponent!=self.root:
                        raise ValueError('Selecciona vertices del componente raiz.')
                    pts.append(knife_xyz(v.geometry))
            if not es and len(pts)==3:
                a,b,d=pts; direction=knife_sub(b,a)
                frame=saw_planar_frame(a,knife_cross(direction,knife_sub(d,a)),pts,direction)
            else:
                frame=saw_frame_from_selection(es,pts)
        elif len(entities)>1:
            if self.edges.selectionCount!=2: raise ValueError('Selecciona una cara plana y una arista recta coplanar.')
            entities=[self.edges.selection(j).entity for j in range(2)]
            faces=[adsk.fusion.BRepFace.cast(e) for e in entities]; edges=[adsk.fusion.BRepEdge.cast(e) for e in entities]
            face=next((x for x in faces if x is not None),None); edge=next((x for x in edges if x is not None),None)
            if face is None or edge is None or face.assemblyContext or edge.assemblyContext or face.body.parentComponent!=self.root or edge.body.parentComponent!=self.root:
                raise ValueError('Selecciona una cara y una arista del componente raiz.')
            plane=adsk.core.Plane.cast(face.geometry)
            if plane is None or adsk.core.Line3D.cast(edge.geometry) is None: raise ValueError('Cara plana y arista recta necesarias.')
            origin=knife_xyz(plane.origin); normal=knife_unit(knife_xyz(plane.normal))
            ep=[knife_xyz(x.geometry) for x in (edge.startVertex,edge.endVertex)]
            if any(abs(knife_dot(knife_sub(x,origin),normal))>.001 for x in ep): raise ValueError('La arista debe estar en el plano de la cara.')
            frame=saw_planar_frame(origin,normal,[knife_xyz(x.geometry) for x in face.vertices]+ep,knife_sub(ep[1],ep[0]))
        else:
            if self.edges.selectionCount!=1: raise ValueError('Selecciona una cara plana o plano.')
            entity=self.edges.selection(0).entity
            face=adsk.fusion.BRepFace.cast(entity)
            if face is not None:
                if face.assemblyContext or face.body.parentComponent!=self.root: raise ValueError('Selecciona una cara del componente raiz.')
                plane=adsk.core.Plane.cast(face.geometry)
                if plane is None: raise ValueError('Selecciona una cara plana.')
                pts=[knife_xyz(x.geometry) for x in face.vertices]
                dirs=[knife_sub(knife_xyz(e.endVertex.geometry),knife_xyz(e.startVertex.geometry)) for e in face.edges if adsk.core.Line3D.cast(e.geometry) is not None]
                frame=saw_planar_frame(knife_xyz(plane.origin),knife_xyz(plane.normal),pts,max(dirs,key=lambda d:knife_dot(d,d)) if dirs else None)
            else:
                plane_obj=adsk.fusion.ConstructionPlane.cast(entity)
                if plane_obj is None or plane_obj.assemblyContext: raise ValueError('Selecciona un plano del componente raiz.')
                plane=plane_obj.geometry; pts=[]
                for target in self.sources or [body]:
                    box=target.boundingBox; lo=knife_xyz(box.minPoint); hi=knife_xyz(box.maxPoint)
                    pts.extend((x,y,z) for x in (lo[0],hi[0]) for y in (lo[1],hi[1]) for z in (lo[2],hi[2]))
                frame=saw_planar_frame(knife_xyz(plane.origin),knife_xyz(plane.normal),pts)
        return frame
    def frame(self):
        c,u,v,n,l,w=self.raw_frame()
        return saw_extend_frame((c,u,v,n,l,w),[h.value for h in self.handles])
    def geometry_kind(self):
        for j in range(self.edges.selectionCount):
            entity=self.edges.selection(j).entity
            if adsk.fusion.BRepFace.cast(entity) is not None: return 'cara_plana'
            if adsk.fusion.ConstructionPlane.cast(entity) is not None: return 'plano'
        return 'aristas_vertices'
    def hide_handles(self):
        for h in self.handles: h.isVisible=False; h.hasMinimumValue=False; h.value=0
        self.base_frame=None
    def update_handles(self):
        frame=self.raw_frame(); c,u,v,n,l,w=frame
        if self.base_frame is None or saw_key(self.base_frame)!=saw_key(frame):
            self.hide_handles(); self.base_frame=frame
            for h,d,half in zip(self.handles,(knife_scale(u,-1),u,knife_scale(v,-1),v),(l/2,l/2,w/2,w/2)):
                origin=knife_add(c,knife_scale(d,half))
                if not h.setManipulator(adsk.core.Point3D.create(*origin),adsk.core.Vector3D.create(*d)):
                    raise ValueError('No se pudo situar un tirador.')
                h.isVisible=True
        # Signed distances: each limit follows the opposite edge so the
        # finite cutting rectangle can shrink without folding or crossing.
        left,right,down,up=(h.value for h in self.handles)
        for h,minimum in zip(self.handles,(.01-l-right,.01-l-left,.01-w-up,.01-w-down)):
            h.minimumValue=min(h.value,minimum); h.isMinimumValueInclusive=True

    def preview_rgb(self,idx):
        return saw_palette_rgb(idx)
    def check(self):
        # Preview only: temporary copies, never change actual bodies.
        self.preview_parts=[]; self.checked=None; self.preview_error=None
        started=time.perf_counter()
        if not self.records:
            self._j60_preview_prefix=(); self._j60_preview_cache=[]; self._j60_registry=None
            return
        prefix=tuple(r['frame_cm'] for r in self.records)
        old_prefix=self._j60_preview_prefix; old_cache=self._j60_preview_cache
        if not old_prefix or prefix[:len(old_prefix)]!=old_prefix:
            old_cache=[]; old_prefix=()
        if self._j60_registry is None:
            registry={}
            for body in saw_bodies(self.root):
                if any(body==source for source in self.sources): continue
                idx=saw_piece_index(body)
                if idx is not None and idx not in registry:
                    try:
                        descriptor=saw_stock_descriptor(body)
                        if descriptor is not None: registry[idx]=descriptor
                    except Exception as exc: self.events.append('Familia previa: '+diagnostic_error(exc))
            self._j60_registry=dict(registry)
        registry=dict(self._j60_registry)
        new_cache=[]
        next_index=max(registry,default=-1)+1
        zones=hits=shown=unclassified=provisional=0; problems=[]
        for source in self.sources:
            try:
                cached=next((x for x in old_cache if x[0]==source),None)
                if cached is not None:
                    result=self.mgr.copy(cached[1]); local_hits=cached[2]; remaining=self.records[len(old_prefix):]
                else:
                    result=self.mgr.copy(source); local_hits=0; remaining=self.records
                if result is None or not result.isTemporary: raise ValueError('Copia temporal no disponible.')
                hits+=local_hits
                for r in remaining:
                    c,u,v,n,l,w=r['frame_cm']; l+=.02; w+=.02
                    tool=knife_box(self.mgr,c,u,v,l,w,.001); before=result.volume
                    # A mark need not intersect every selected body.
                    probe=self.mgr.copy(result)
                    if not self.mgr.booleanOperation(probe,tool,adsk.fusion.BooleanTypes.DifferenceBooleanType): continue
                    removed=before-probe.volume
                    if removed<=1e-9: continue
                    if not probe.isSolid or removed>l*w*.001+max(1e-6,l*w*.001*1e-5): raise ValueError('Resultado provisional inesperado.')
                    result=probe; hits+=1; local_hits+=1
                new_cache.append((source,result,local_hits))
                zones+=result.lumps.count
                if not local_hits or result.lumps.count<2: continue
                lumps=list(result.lumps)
                # The largest zone is the default remainder only if it cannot
                # be identified as a bar. Never tint an uncertain remainder.
                largest=max(range(len(lumps)),key=lambda i:lumps[i].volume)
                for number,lump in enumerate(lumps):
                    piece=None; descriptor=None; rgb=None
                    try:
                        box=lump.boundingBox
                        lo=knife_xyz(box.minPoint); hi=knife_xyz(box.maxPoint)
                        dims=[max(hi[i]-lo[i]+.00002,.00002) for i in range(3)]
                        center=tuple((lo[i]+hi[i])/2 for i in range(3))
                        candidate=knife_intersect(self.mgr,result,knife_box(self.mgr,center,(1,0,0),(0,1,0),*dims))
                        if candidate.lumps.count==1 and abs(candidate.volume-lump.volume)<=max(1e-7,lump.volume*1e-8): piece=candidate
                    except Exception as exc: self.events.append('Aislamiento provisional: '+diagnostic_error(exc))
                    if piece is not None:
                        try: descriptor=saw_stock_descriptor(piece)
                        except Exception as exc: self.events.append('Familia provisional: '+diagnostic_error(exc))
                    if descriptor is not None:
                        idx=next((i for i,d in registry.items() if saw_cut_equal(descriptor,d)),None)
                        if idx is None:
                            idx=next_index; next_index+=1; registry[idx]=descriptor
                        rgb=self.preview_rgb(idx)
                    else:
                        unclassified+=1
                        if number==largest: continue
                        rgb=(125,130,136)  # neutral: no certified family
                    try:
                        # Mesh the actual separated lump, not its clipping box.
                        # Fall back to the isolated body or face meshes if needed.
                        data=None
                        for entity in (piece,lump):
                            if entity is None: continue
                            try:
                                mesh=entity.meshManager.createMeshCalculator().calculate()
                                if mesh is not None and mesh.triangleCount:
                                    coords=list(mesh.nodeCoordinatesAsDouble); indices=list(mesh.nodeIndices)
                                    if not coords or len(coords)%3 or not indices or len(indices)%3 or min(indices)<0 or max(indices)>=len(coords)//3: continue
                                    data=(coords,indices,[]); break
                            except Exception as exc: self.events.append('Malla provisional: '+diagnostic_error(exc))
                        if data is None:
                            coords=[]; indices=[]
                            for face in lump.faces:
                                mesh=face.meshManager.createMeshCalculator().calculate()
                                if mesh is None or not mesh.triangleCount: raise ValueError('Malla de cara vacia.')
                                offset=len(coords)//3
                                coords.extend(mesh.nodeCoordinatesAsDouble)
                                indices.extend(offset+i for i in mesh.nodeIndices)
                            if not indices: raise ValueError('Malla vacia.')
                            data=(coords,indices,[])
                        self.preview_parts.append(('mesh',data,rgb,source))
                        if descriptor is None: provisional+=1
                        else: shown+=1
                    except Exception as exc:
                        if descriptor is not None: unclassified+=1
                        self.events.append('Pieza provisional: '+diagnostic_error(exc))
            except Exception as exc: problems.append(diagnostic_error(exc))
        self._j60_preview_prefix=prefix; self._j60_preview_cache=new_cache
        self.checked={'zones':zones,'hits':hits,'shown':shown,'unclassified':unclassified,'provisional':provisional,'seconds':round(time.perf_counter()-started,3)}
        if problems: self.preview_error='; '.join(problems)
    def mark_status(self):
        msg='%d cortes marcados.'%len(self.records)
        if self.checked:
            msg+=' %d zonas; %d barras con color provisional.'%(self.checked['zones'],self.checked['shown'])
            if self.checked['provisional']: msg+=' %d zonas grises sin familia verificada.'%self.checked['provisional']
            if self.checked['unclassified']: msg+=' %d zonas sin familia verificada.'%self.checked['unclassified']
            if not self.checked['shown']: msg+=' No se ha confirmado una barra independiente.'
        if self.preview_error: msg+=' Vista no verificada: '+self.preview_error
        if self.records: msg+=' Puedes pulsar CORTAR.'
        self.say(msg)
    def draw_blade(self,frame,confirmed=False,outline_only=False):
        corners=saw_corners(frame)
        color=(150,156,163,255) if confirmed else (255,125,0,255)
        # Outline and diagonals are a fallback if the GPU mesh is unavailable.
        self.draw_line(corners+[corners[0]],color,3 if confirmed else 6)
        self.draw_line([corners[0],corners[2]],color,2)
        self.draw_line([corners[1],corners[3]],color,2)
        # A coplanar fill can overlap the native selected face. Keep the
        # outline and diagonals, without a second face in the same plane.
        if outline_only: return
        try:
            coords=adsk.fusion.CustomGraphicsCoordinates.create([q for p in corners for q in p])
            g=self.graphics.addMesh(coords,[0,1,2,0,2,3,2,1,0,3,2,0],[],[])
            if g is None: raise ValueError('Malla de plano no disponible.')
            g.isSelectable=False
            g.color=adsk.fusion.CustomGraphicsShowThroughColorEffect.create(adsk.core.Color.create(*color),.25)
            g.setOpacity(.25 if confirmed else .55,True); g.depthPriority=5
        except Exception as exc: self.events.append('Malla sierra: '+diagnostic_error(exc))
    def clear(self):
        # Only SIERRA-owned graphics, never model bodies or other add-ins.
        group=self.graphics
        self.graphics=None
        saw_delete_group(group,self.events)
        saw_clear_graphics(self.root,self.events)
    def redraw(self,frame=None,show=False):
        self.clear()
        if self.closing or self.app.activeDocument!=self.doc: return
        if self.sources and not all(b.isValid and b.isVisible for b in self.sources):
            self.refresh(); return
        if not self.records and frame is None:
            self.refresh(); return
        self.graphics=self.root.customGraphicsGroups.add()
        if self.graphics is None: raise ValueError('Grupo grafico no disponible.')
        self.graphics.id=_saw_graphics_id
        # Overlay, do not hide the source: its edges must remain selectable.
        rendered=0
        for kind,piece,rgb,source in self.preview_parts:
            if not source.isValid or not source.isVisible: continue
            g=None
            try:
                if kind=='mesh':
                    coords,indices,normals=piece
                    g=self.graphics.addMesh(adsk.fusion.CustomGraphicsCoordinates.create(coords),indices,normals,indices if normals else [])
                else: continue  # Never create BRep overlays in SIERRA J29.
                if g is None: raise ValueError('Grafico de pieza no disponible.')
                g.isSelectable=False
                # Show-through overlay: colour remains visible over opaque source.
                # Only this provisional piece is translucent, never the source body.
                g.color=adsk.fusion.CustomGraphicsShowThroughColorEffect.create(adsk.core.Color.create(*rgb,255),.80)
                if not g.setOpacity(.68,True): self.events.append('Opacidad grafica no aplicada.')
                g.depthPriority=2
                rendered+=1
            except Exception as exc:
                self.events.append('Color provisional: '+diagnostic_error(exc))
                if g is not None:
                    try: g.deleteMe()
                    except Exception: pass
        if self.preview_parts and rendered<len(self.preview_parts):
            self.say(self.status.text+' Vista: %d/%d zonas coloreadas; el cuerpo original sigue opaco.'%(rendered,len(self.preview_parts)))
        for r in self.records:
            self.draw_blade(r['frame_cm'],True,r.get('geometry')=='cara_plana')
        if frame is not None:
            self.draw_blade(frame,outline_only=self.geometry_kind()=='cara_plana')
        self.refresh()
    def render_preview(self):
        if self.closing: return
        try:
            try: self.pending_frame=self.frame() if self.edges.selectionCount else None
            except Exception: self.pending_frame=None
            self.redraw(self.pending_frame)
        except Exception as exc:
            self.events.append('Preview: '+diagnostic_error(exc)); self.clear()
    def changed(self,id):
        if self.busy or self.closing: return
        if self.through_picker is not None:
            self.through_picker.clear_hover()
        self.busy=True
        try:
            if id=='saw_report':
                self.export(); return
            if id=='saw_clean_view':
                if self.records or self.pending_frame is not None or self.edges.selectionCount:
                    self.say('Termina o deshaz las marcas antes de limpiar la vista.'); return
                self.clear(); self.preview_parts=[]
                remaining,errors=saw_clean_view(self.app,self.root,self.events)
                saw_reset_viewport(self.app,self.doc,[],self.events)
                self.say('Vista limpiada. %d grupos graficos pendientes; %d incidencias de auxiliares. Si sigue un residuo, guarda y vuelve a abrir el diseno para distinguirlo de una cara real.'%(remaining,errors))
                return
            if id=='saw_reclassify':
                if self.records:
                    self.say('Termina o deshaz las marcas antes de revisar colores.'); return
                self._j60_registry=None
                self.reclassify(); return
            if id=='saw_mark':
                if self.body_input.selectionCount: raise ValueError('Confirma la geometria antes de marcar.')
                frame=self.frame()
                if any(saw_key(r['frame_cm'])==saw_key(frame) for r in self.records):
                    self.say('Corte ya marcado.'); return
                self.records.append({'number':len(self.records)+1,'frame_cm':frame,'geometry':self.geometry_kind()})
                self.body_input.isVisible=False
                self.undo_input.isEnabled=True
                self.edges.clearSelection(); self.pending_frame=None; self.hide_handles(); self.edges.hasFocus=True
                self.check(); self.mark_status(); self.redraw()
                return
            elif id=='saw_undo':
                if not self.records: return
                removed=self.records.pop()
                self.pending_frame=None
                self.edges.clearSelection()
                self.hide_handles()
                self.body_input.isVisible=not self.records
                self.undo_input.isEnabled=bool(self.records)
                self.check()
                self.redraw()
                self.mark_status()
                self.say('Deshecho corte %d. '%removed['number']+self.status.text)
                return
            elif id=='saw_body':
                selected=self.selected_bodies()
                if not selected: return
                if not all(self.valid_body(b) for b in selected):
                    self.say('Selecciona cuerpos solidos del componente raiz.'); return
                if self.records:
                    self.say('Termina los cortes marcados antes de cambiar cuerpos.'); return
                self.sources=selected; self.source=selected[0]
                self._j60_preview_prefix=(); self._j60_preview_cache=[]; self._j60_registry=None
                if self.through_picker is not None: self.through_picker.cache_key=None
                self.pending_frame=None; self.hide_handles()
                self.say('%d cuerpos seleccionados. Pulsa Geometria para definir la sierra.'%len(selected))
                return
            if id in ('saw_body','knife_edges') or id.startswith('saw_extent_'):
                try:
                    if self.records and self.body_input.selectionCount and self.selected_bodies()!=self.sources:
                        raise ValueError('No cambies los cuerpos durante un lote de cortes.')
                    if self.body_input.selectionCount:
                        selected=self.selected_bodies()
                        if not all(self.valid_body(b) for b in selected): raise ValueError('Cuerpos no validos.')
                        self.sources=selected; self.source=selected[0]
                        self._j60_preview_prefix=(); self._j60_preview_cache=[]; self._j60_registry=None
                        self.body_input.clearSelection()
                    self.update_handles()
                    self.pending_frame=self.frame()
                    self.say('%d cuerpos; %d marcas. Ajusta las cuatro flechas y MARCAR CORTE.'%(len(self.sources),len(self.records)))
                    self.redraw(self.pending_frame)
                except ValueError as exc:
                    self.pending_frame=None
                    if not id.startswith('saw_extent_'): self.hide_handles()
                    self.say(str(exc)); self.redraw()
        except Exception as exc:
            self.say('Error: '+diagnostic_error(exc)); self.events.append(traceback.format_exc())
        finally: self.busy=False
    def export(self):
        dlg=self.app.userInterface.createFileDialog(); dlg.title='Informe general SIERRA'; dlg.filter='JSON (*.json)'; dlg.initialFilename='LDH_sierra_informe_J95.json'
        if dlg.showSave()!=adsk.core.DialogResults.DialogOK: return
        path=dlg.filename
        if not path.lower().endswith('.json'): path+='.json'
        budget={'triangles':0,'faces':DIAGNOSTIC_FACE_LIMIT}
        bodies=[diagnostic_body(body,{'body':body.name},budget) for body in saw_bodies(self.root)]
        save_diagnostic(path,{'version':VERSION,'color_report':self.aux_state.get('color_report',{}),'bodies':bodies,'events':self.events,'last_cut':self.aux_state.get('last_cut'),'last_cut_events':self.aux_state.get('last_cut_events',[]),'surfaces':saw_surface_inventory(self.root),'open_setup_seconds':self.aux_state.get('open_setup_seconds'),'marked_cuts':self.records,'active_frame_cm':self.pending_frame,'preview':self.checked,'preview_error':self.preview_error,'selected_bodies':[b.name for b in self.sources if b.isValid],'not_for_production':True})
        self.say('Diagnostico guardado: '+path)
    def release_cut_display(self):
        for action in (lambda: self.edges.clearSelection(),lambda: self.body_input.clearSelection(),
                       self.hide_handles,lambda: self.app.userInterface.activeSelections.clear()):
            try: action()
            except Exception as exc: self.events.append('Liberar seleccion SIERRA: '+diagnostic_error(exc))
    def execute_native(self):
        if self.app.activeDocument!=self.doc: raise RuntimeError('Ha cambiado el documento activo.')
        started=time.perf_counter()
        design=self.design; root=self.root
        if not self.records: raise RuntimeError('Marca al menos un corte.')
        if self.records and self.body_input.selectionCount: raise RuntimeError("Termina el lote antes de cambiar cuerpos.")
        if not self.sources and self.body_input.selectionCount:
            self.sources=self.selected_bodies(); self.source=self.sources[0]
        if not self.sources or not all(self.valid_body(b) for b in self.sources): raise RuntimeError("Cuerpos no validos.")
        if self.source is None or not self.source.isValid or self.source.parentComponent!=root or self.source.assemblyContext or not self.source.isSolid: raise RuntimeError('Cuerpo no valido.')
        frames=list(self.records)
        if not frames and self.edges.selectionCount:
            frame=self.frame()
            if not any(saw_key(r['frame_cm'])==saw_key(frame) for r in frames): frames.append({'number':len(frames)+1,'frame_cm':frame})
        if not frames: raise RuntimeError('Marca al menos un corte.')
        self.closing=True
        self._j95_cut_started=True
        self._j95_refresh_bodies=list(self.sources)
        self.close_display()
        # Frames are already stored as numbers: no live face selection is
        # needed for native splitting. Release native selection/manipulators.
        self.release_cut_display()
        self.clear()
        saw_clean_view(self.app,root,self.events)
        self.preview_parts=[]; self.pending_frame=None
        self._j60_preview_cache=[]; self._j60_preview_prefix=(); self._j60_registry=None
        self.refresh()
        state=self.aux_state
        existing=saw_bodies(root)
        excluded=[b for b in existing if not any(b==x for x in self.sources)]
        previous=[b for b in excluded if saw_managed_body(b)]
        # Capture actual original appearances, not a synthetic grey.
        origins=[(self.mgr.copy(b),None if saw_is_family_appearance(b.appearance) else b.appearance) for b in self.sources]
        def eligible(body):
            return not any(x.isValid and x==body for x in excluded)
        logs=[]; successful=[]; pending=[]; failed=[]
        for r in frames:
            number=r['number']; frame=r['frame_cm']; c,u,v,n,l,w=frame
            planar=r.get('geometry') in ('cara_plana','plano')
            logs.append('Corte %d: geometria %s.'%(number,r.get('geometry','no registrada')))
            # Extend only the finite blade perimeter by 0.1 mm per side.
            l+=.02; w+=.02; frame=(c,u,v,n,l,w)
            count_at_start=len(saw_bodies(root))
            surface=None; outcomes=[]; problems=[]
            try:
                surface=saw_insert_tool(design,root,saw_sheet(self.mgr,frame),"superficie %d"%number)
                if surface is None: raise RuntimeError('No se pudo insertar superficie limitada.')
                tool=knife_box(self.mgr,c,u,v,l,w,.001)
                targets=[]
                for b in saw_bodies(root):
                    if not eligible(b): continue
                    probe=self.mgr.copy(b); before=probe.volume
                    if self.mgr.booleanOperation(probe,tool,adsk.fusion.BooleanTypes.DifferenceBooleanType) and before-probe.volume>1e-9:
                        extended=planar and saw_verified_extended_plane(self.mgr,b,frame,probe,logs)
                        targets.append((b,extended))
                if not targets: raise RuntimeError('No intersecta material (o corte ya existente).')
                for b,extended in targets:
                    if not b.isValid:
                        problems.append('Referencia de cuerpo invalidada.'); continue
                    before_bodies=saw_bodies(root)
                    other_bodies=[old for old in before_bodies if old!=b]
                    origin=saw_source_origin(b)
                    before_count=len(before_bodies); before_vol=saw_volume(before_bodies); tol=max(1e-6,before_vol*1e-7)
                    try:
                        features=root.features.splitBodyFeatures
                        # Extended planar face only when its full extent has
                        # passed the temporary geometry equivalence check.
                        splitting_tool=surface.faces.item(0) if extended else surface
                        logs.append('Corte %d / %s: %s.'%(number,b.name,'cara plana extendida verificada' if extended else 'superficie limitada'))
                        features.add(features.createInput(b,splitting_tool,extended))
                    except Exception as exc: logs.append('Division nativa %d: %s'%(number,diagnostic_error(exc)))
                    after_count=len(saw_bodies(root)); after_vol=saw_volume(saw_bodies(root))
                    # In direct modelling Fusion may return None even on success.
                    if after_count>before_count and abs(after_vol-before_vol)<=tol:
                        try: saw_changed_children(root,other_bodies,origin)
                        except Exception as exc: raise RuntimeError('Procedencia: '+diagnostic_error(exc)+'; se detiene por seguridad.')
                        outcomes.append('division nativa plana extendida' if extended else 'division nativa'); continue
                    if after_count!=before_count or abs(after_vol-before_vol)>tol or not b.isValid:
                        raise RuntimeError('Estado geometrico inesperado tras division; se detiene por seguridad.')
                    if extended:
                        # A verified complete planar split must separate without
                        # cutting a physical 0.01 mm groove. Do not mask a native
                        # split failure with material removal.
                        problems.append('La division de cara plana no separo el cuerpo; no se ha aplicado ranura. Revisa la marca.')
                        continue
                    cutter=None; error=None
                    try:
                        cutter=saw_insert_tool(design,root,knife_box(self.mgr,c,u,v,l,w,.001),"ranura %d"%number)
                        if cutter is None: raise RuntimeError('No se pudo crear sierra auxiliar.')
                        tools=adsk.core.ObjectCollection.create(); tools.add(cutter)
                        combines=root.features.combineFeatures; inp=combines.createInput(b,tools)
                        inp.operation=adsk.fusion.FeatureOperations.CutFeatureOperation; inp.isKeepToolBodies=False
                        combines.add(inp)
                    except Exception as exc: error=diagnostic_error(exc)
                    finally:
                        saw_dispose_tool(design,cutter)
                    now=saw_bodies(root); removed=before_vol-saw_volume(now)
                    if removed>1e-9 and removed<=l*w*.001+max(1e-6,l*w*.001*1e-5) and len(now)>=before_count:
                        try: saw_changed_children(root,other_bodies,origin)
                        except Exception as exc: raise RuntimeError('Procedencia: '+diagnostic_error(exc)+'; se detiene por seguridad.')
                        outcomes.append('ranura local 0.01 mm'); continue
                    if abs(removed)<=1e-9 and len(now)==before_count:
                        problems.append(error or 'Sin cambio de volumen ni separacion.'); continue
                    raise RuntimeError('Estado geometrico inesperado tras corte; se detiene por seguridad.')
            except Exception as exc:
                problems.append(diagnostic_error(exc))
                if 'se detiene por seguridad' in str(exc):
                    logs.append('Corte %d: %s'%(number,diagnostic_error(exc)))
                    raise RuntimeError('\n'.join(logs))
            finally:
                saw_dispose_tool(design,surface)
                saw_hide_aux_surfaces(root,logs)
            if outcomes and not problems:
                count_now=len(saw_bodies(root))
                if count_now>count_at_start:
                    successful.append(number)
                    cut_status='SEPARACION REAL'
                else:
                    pending.append(number)
                    cut_status='SEPARACION PENDIENTE'
                logs.append('Corte %d: %s; %s; %d cuerpos.'%(number,cut_status,', '.join(outcomes),count_now))
            else:
                failed.append(number)
                logs.append('Corte %d: %s%s'%(number,'Parcial. ' if outcomes else '', '; '.join(problems) or 'No aplicado.'))
        descendants=[b for b in saw_bodies(root) if eligible(b)]
        self._j95_refresh_bodies=list(descendants)
        native_seconds=time.perf_counter()-started
        report={}
        pieces,groups,unresolved,color_errors=saw_reclassify_all(self.app,design,root,self.mgr,origins,logs,report)
        state["color_report"]=report
        state['pieces']=pieces
        if unresolved: logs.append('%d cuerpos pendientes sin colorear.'%unresolved)
        folders_started=time.perf_counter()
        aux_report=saw_group_aux_surfaces(root,logs)
        model_report=saw_group_model_bodies(root,logs)
        aux_report['errors'].extend(saw_hide_aux_surfaces(root,logs))
        timing={"native_seconds":round(native_seconds,3),"classification_seconds":report["summary"]["seconds"],"folders_seconds":round(time.perf_counter()-folders_started,3),"total_seconds":round(time.perf_counter()-started,3)}
        aux_grouped=aux_report['moved']
        self.result_summary={'bodies':len(descendants),'groups':groups,'successful':successful,'pending':pending,'failed':failed,'color_errors':color_errors,'aux_grouped':aux_grouped,'aux_report':aux_report,'model_report':model_report,'log':logs,'timing':timing}
        state['last_cut']=self.result_summary
        state['last_cut_events']=list(self.events)
        self.finished=True
        msg='%d cuerpos resultantes del corte.'%len(descendants)
        if successful: msg+=' Separacion real.'
        if pending: msg+=' Sigue unido: necesita otro corte.'
        if failed:
            failures=[line for line in logs if line.startswith('Corte ') and (': Parcial.' in line or ': La division' in line or ': No ' in line or ': Sin ' in line or ': RuntimeError' in line)]
            msg+=' Corte no completado: '+('; '.join(failures[-2:] or logs[-2:]))
        if color_errors: msg+=' Color no verificado: '+color_errors[0]
        elif groups: msg+=' %d grupos coloreados.'%len(groups)
        if unresolved: msg+=' %d cuerpos pendientes sin colorear.'%unresolved
        if aux_report['found'] or aux_report['errors']: msg+=' '+saw_aux_report_text(aux_report)
        if model_report['found'] or model_report['errors']: msg+=' '+saw_model_report_text(model_report)
        state['last']=msg
        self.app.activeViewport.refresh()
        self.reopen=True
        try: self.app.log(msg)
        except Exception: pass

_saw_graphics_id='Roman_LDHconnectV2_SIERRA_preview'

def saw_delete_group(group,events):
    if group is None: return True
    try:
        if not group.isValid: return True
    except Exception as exc:
        events.append('SIERRA validez: '+diagnostic_error(exc)); return False
    try: group.isVisible=False
    except Exception as exc: events.append('SIERRA ocultar grupo: '+diagnostic_error(exc))
    try:
        for i in range(group.count-1,-1,-1):
            try:
                child=group.item(i)
                if child is None or not child.isValid: continue
                try: child.isVisible=False
                except Exception as exc: events.append('SIERRA ocultar hijo: '+diagnostic_error(exc))
                try:
                    if not child.deleteMe() and child.isValid: events.append('SIERRA grafico hijo pendiente.')
                except Exception as exc: events.append('SIERRA borrar hijo: '+diagnostic_error(exc))
            except Exception as exc: events.append('SIERRA hijo: '+diagnostic_error(exc))
    except Exception as exc: events.append('SIERRA enumerar grupo: '+diagnostic_error(exc))
    try:
        if not group.isValid: return True
        if group.deleteMe(): return True
        if not group.isValid: return True
        events.append('SIERRA grupo pendiente.')
    except Exception as exc: events.append('SIERRA borrar grupo: '+diagnostic_error(exc))
    return False

def saw_clear_graphics(root,events):
    remaining=0
    try:
        groups=root.customGraphicsGroups
        for i in range(groups.count-1,-1,-1):
            try:
                group=groups.item(i)
                if group is not None and group.isValid and group.id in (_saw_graphics_id, _saw_hover_id):
                    if not saw_delete_group(group,events): remaining+=1
            except Exception as exc:
                remaining+=1; events.append('Limpieza SIERRA elemento: '+diagnostic_error(exc))
    except Exception as exc:
        remaining+=1; events.append('Limpieza SIERRA: '+diagnostic_error(exc))
    return remaining


def saw_clean_view(app,root,events):
    # Only owned overlays and identified non-solid auxiliary surfaces.
    # Never touch native body appearances, solids, decals or other add-ins.
    for review in list(_review_sessions):
        try:
            if review.graphics_root==root: review.close_graphics()
        except Exception as exc: events.append('Limpieza Despiece: '+diagnostic_error(exc))
    review_clear_root(root,app)
    remaining=saw_clear_graphics(root,events)
    errors=saw_hide_aux_surfaces(root,events)
    try: app.activeViewport.refresh()
    except Exception as exc: events.append('Refrescar vista: '+diagnostic_error(exc))
    return remaining,len(errors)

def saw_reset_viewport(app,doc,bodies,events):
    # Run after the command transaction has ended. Invalidate display caches
    # without editing geometry, appearances, camera or hidden bodies.
    if not doc.isValid or app.activeDocument!=doc: return False
    vp=app.activeViewport
    hidden=[]; old_style=None
    try:
        try: old_style=vp.visualStyle
        except Exception as exc: events.append('Estilo SIERRA: '+diagnostic_error(exc))
        for body in bodies:
            try:
                if body.isValid and body.isVisible and body.isLightBulbOn:
                    hidden.append(body)
                    body.isLightBulbOn=False
            except Exception as exc: events.append('Renovar visualizacion cuerpo: '+diagnostic_error(exc))
        try: vp.refresh()
        except Exception as exc: events.append('Refresco SIERRA: '+diagnostic_error(exc))
        if old_style is not None:
            try:
                styles=adsk.core.VisualStyles
                alternate=styles.WireframeVisualStyle if old_style!=styles.WireframeVisualStyle else styles.ShadedVisualStyle
                vp.visualStyle=alternate
                vp.refresh()
            except Exception as exc: events.append('Invalidar vista SIERRA: '+diagnostic_error(exc))
    finally:
        for body in reversed(hidden):
            try:
                if body.isValid: body.isLightBulbOn=True
            except Exception as exc: events.append('Restaurar visualizacion cuerpo: '+diagnostic_error(exc))
        if old_style is not None:
            try: vp.visualStyle=old_style
            except Exception as exc: events.append('Restaurar estilo SIERRA: '+diagnostic_error(exc))
        try: vp.refresh()
        except Exception as exc: events.append('Refresco final SIERRA: '+diagnostic_error(exc))
    return True

_saw_cleanup_queue=[]
_saw_reopen_id='Roman_LDHconnectV2_SawContinue_J37'
_saw_cleanup_phase=0
_saw_event=None
_saw_next_doc=None

def saw_screen_segment_distance(p,a,b):
    dx=b.x-a.x; dy=b.y-a.y; d=dx*dx+dy*dy
    t=max(0.,min(1.,((p.x-a.x)*dx+(p.y-a.y)*dy)/d)) if d>1e-12 else 0.
    return math.hypot(p.x-a.x-t*dx,p.y-a.y-t*dy)

# J56: actual edge/vertex selection using screen-space proximity. Native selection
# remains the fallback for faces, planes, and when no valid candidate is displayed.
_saw_pick_queue=[]
_saw_hover_id='Roman_LDHconnectV2_SIERRA_hover_J56'

def saw_pick_candidate(entries,p):
    best=None
    for entity,kind,points,projected,depths in entries:
        a=projected[0]
        if kind=='vertex':
            d=math.hypot(p.x-a.x,p.y-a.y)
            if d>5.: continue
            depth=depths[0]
        else:
            b=projected[1]
            if p.x<min(a.x,b.x)-5 or p.x>max(a.x,b.x)+5 or p.y<min(a.y,b.y)-5 or p.y>max(a.y,b.y)+5: continue
            dx=b.x-a.x; dy=b.y-a.y; dd=dx*dx+dy*dy
            if dd<.25: continue
            u=max(0.,min(1.,((p.x-a.x)*dx+(p.y-a.y)*dy)/dd))
            d=math.hypot(p.x-a.x-u*dx,p.y-a.y-u*dy)
            if d>5.: continue
            depth=depths[0]+u*(depths[1]-depths[0])
        # Prefer endpoints only inside the small vertex tolerance; front wins
        # projected ties. Never manufacture an approximate model-space point.
        score=(round(d*2)/2-(1. if kind=='vertex' else 0.),depth,d)
        if best is None or score<best[0]: best=(score,(entity,kind,points))
    return best[1] if best else None

# J60: screen grid. Long/diagonal segments that cover too many cells
# use the exact original search; candidate ordering is unchanged.
def saw_pick_grid(entries,cell=48):
    grid={}; broad=[]
    for i,entry in enumerate(entries):
        pts=entry[3]
        x0=math.floor((min(p.x for p in pts)-5.)/cell); x1=math.floor((max(p.x for p in pts)+5.)/cell)
        y0=math.floor((min(p.y for p in pts)-5.)/cell); y1=math.floor((max(p.y for p in pts)+5.)/cell)
        if (x1-x0+1)*(y1-y0+1)>256:
            broad.append(i); continue
        for x in range(x0,x1+1):
            for y in range(y0,y1+1): grid.setdefault((x,y),[]).append(i)
    return grid,broad

def saw_pick_grid_entries(entries,index,p,cell=48):
    grid,broad=index
    ids=sorted(grid.get((math.floor(p.x/cell),math.floor(p.y/cell)),[])+broad)
    return (entries[i] for i in ids)

class SawThroughPicker:
    def __init__(self,session):
        self.s=session; self.group=None; self.hover=None; self.cursor=None
        self.down=None; self.cache_key=None; self.entries=[]; self.warned=set()
        self.handlers=[]; self.closed=False; self.native=None; self.pick_grid=None
    def log(self,where,exc):
        if where not in self.warned:
            self.warned.add(where); self.s.events.append('Seleccion J56 '+where+': '+diagnostic_error(exc))
    def selected(self):
        i=self.s.edges
        return [i.selection(j).entity for j in range(i.selectionCount)]
    def active(self):
        s=self.s
        return not self.closed and not s.closing and not s.busy and s.edges.isValid and s.edges.hasFocus and s.edges.isVisible and s.edges.selectionCount<3 and bool(s.sources) and s.app.activeDocument==s.doc
    def clear_hover(self,refresh=False):
        group=self.group; self.group=None; self.hover=None; self.cursor=None
        if group is not None:
            saw_delete_group(group,self.s.events)
            if refresh:
                try: self.s.app.activeViewport.refresh()
                except Exception: pass
    def close(self):
        self.closed=True; self.down=None; self.entries=[]; self.cache_key=None; self.native=None; self.pick_grid=None
        self.clear_hover()
        try:
            groups=self.s.root.customGraphicsGroups
            for k in range(groups.count-1,-1,-1):
                g=groups.item(k)
                if g is not None and g.isValid and g.id==_saw_hover_id: saw_delete_group(g,self.s.events)
        except Exception as exc: self.log('limpieza',exc)
        for event,handler in self.handlers:
            try: event.remove(handler)
            except Exception: pass
        self.handlers=[]
    def camera_key(self,vp):
        c=vp.camera
        return (vp.width,vp.height,knife_xyz(c.eye),knife_xyz(c.target),knife_xyz(c.upVector),c.viewExtents,c.cameraType)
    def project(self,vp):
        key=self.camera_key(vp)
        if key==self.cache_key: return
        eye=knife_xyz(vp.camera.eye); direction=knife_unit(knife_sub(knife_xyz(vp.camera.target),eye))
        self.entries=[]; self.cache_key=None
        for body in saw_bodies(self.s.root):
            if not body.isValid or not body.isVisible or not self.s.valid_body(body): continue
            for kind,items in (('vertex',body.vertices),('edge',body.edges)):
                for e in items:
                    try:
                        if not e.isValid: continue
                        if kind=='vertex': pts=(e.geometry,)
                        else:
                            if adsk.core.Line3D.cast(e.geometry) is None: continue
                            pts=(e.startVertex.geometry,e.endVertex.geometry)
                        ds=tuple(knife_dot(knife_sub(knife_xyz(p),eye),direction) for p in pts)
                        if any(d<=0 for d in ds): continue
                        pp=tuple(vp.modelToViewSpace(p) for p in pts)
                        if any(q is None or not math.isfinite(q.x) or not math.isfinite(q.y) for q in pp): continue
                        self.entries.append((e,kind,pts,pp,ds))
                    except Exception as exc: self.log('proyeccion',exc)
        self.pick_grid=saw_pick_grid(self.entries)
        self.cache_key=key
    def valid(self,entity):
        try: return entity.isValid and entity.body.isVisible and self.s.valid_body(entity.body)
        except Exception: return False
    def draw(self,vp,candidate):
        entity,kind,points=candidate
        # Only the single hovered entity is drawn over occluding bodies; nothing
        # changes on the model, camera, or general display style.
        group=self.s.root.customGraphicsGroups.add()
        if group is None: raise RuntimeError('No se pudo crear preseleccion.')
        self.group=group; group.id=_saw_hover_id; group.isSelectable=False
        try:
            if kind=='edge': coords=[q for p in points for q in knife_xyz(p)]
            else:
                p=knife_xyz(points[0]); c=vp.camera
                view=knife_unit(knife_sub(knife_xyz(c.target),knife_xyz(c.eye)))
                up=knife_unit(knife_xyz(c.upVector)); right=knife_unit(knife_cross(view,up))
                up=knife_unit(knife_cross(right,view))
                center=vp.modelToViewSpace(points[0]); coords=[]
                for axis in (right,up):
                    end=vp.modelToViewSpace(adsk.core.Point3D.create(*knife_add(p,axis)))
                    scale=math.hypot(end.x-center.x,end.y-center.y)
                    if scale<1e-8: raise ValueError('Escala de punto no disponible.')
                    delta=knife_scale(axis,3.5/scale)
                    coords.extend(knife_sub(p,delta)); coords.extend(knife_add(p,delta))
            g=group.addLines(adsk.fusion.CustomGraphicsCoordinates.create(coords),list(range(len(coords)//3)),False)
            if g is None: raise RuntimeError('No se pudo dibujar preseleccion.')
            g.isSelectable=False; g.weight=3; g.depthPriority=20
            g.color=adsk.fusion.CustomGraphicsShowThroughColorEffect.create(adsk.core.Color.create(60,160,255,255),1.)
            vp.refresh()
        except Exception:
            self.clear_hover(True); raise
    def move(self,args):
        if not self.active() or args.viewport is None or args.viewportPosition is None or int(args.button)!=0:
            self.native=None; self.clear_hover(True); return
        vp=args.viewport; p=args.viewportPosition
        self.project(vp)
        candidate=saw_pick_candidate(saw_pick_grid_entries(self.entries,self.pick_grid,p) if self.pick_grid is not None else self.entries,p)
        if candidate is None or not self.valid(candidate[0]) or candidate[0] in self.selected():
            self.clear_hover(True); return
        # If Fusion already highlights this exact native edge/vertex, do not
        # draw a second highlight or interfere with normal selection.
        if self.native is not None and candidate[0]==self.native[0] and math.hypot(p.x-self.native[1],p.y-self.native[2])<=8.:
            self.clear_hover(True); return
        if self.hover is not None and candidate[0]==self.hover[0] and self.group is not None and self.group.isValid:
            self.cursor=(p.x,p.y); return
        self.clear_hover()
        self.draw(vp,candidate)
        self.hover=candidate; self.cursor=(p.x,p.y)
    def matches_cursor(self,args,tolerance=3.):
        p=args.viewportPosition
        return self.cursor is not None and p is not None and math.hypot(p.x-self.cursor[0],p.y-self.cursor[1])<=tolerance
    def press(self,args):
        self.down=None
        if int(args.button)!=1 or int(args.keyboardModifiers)!=0 or not self.active() or self.hover is None or not self.matches_cursor(args): return
        entity=self.hover[0]
        if not self.valid(entity) or entity in self.selected(): return
        self.down=(entity,self.selected(),self.cursor,self.cache_key)
    def click(self,args):
        pending=self.down; self.down=None
        if pending is None or int(args.button) not in (0,1) or int(args.keyboardModifiers)!=0 or args.viewport is None: return
        entity,before,xy,key=pending; p=args.viewportPosition
        if p is None or math.hypot(p.x-xy[0],p.y-xy[1])>3 or self.camera_key(args.viewport)!=key or not self.valid(entity): return
        # Run after Fusion's own click handling. Avoid duplicates and do not
        # accept an unrelated front-face selection when the user saw our edge.
        _saw_pick_queue.append((self,entity,before))
        if not self.s.app.fireCustomEvent(_saw_reopen_id):
            _saw_pick_queue.pop(); self.log('clic','No se pudo encolar la seleccion.')
    def commit(self,entity,before):
        s=self.s; i=s.edges
        if self.closed or s.closing or s.busy or s.app.activeDocument!=s.doc or not i.isValid or not i.isVisible or not self.valid(entity) or len(before)>=3: return
        expected=before+[entity]; actual=self.selected()
        if actual==expected: self.clear_hover(True); return
        # A stale click must not overwrite arbitrary subsequent selections.
        if len(actual)>len(before)+1 or (actual!=before and len(actual)>len(before) and actual[:len(before)]!=before):
            self.clear_hover(True); s.say('Seleccion simultanea: repite el clic sobre la arista.'); return
        if any(not e.isValid for e in before): return
        s.busy=True
        try:
            if actual!=before:
                i.clearSelection()
                for e in before:
                    if not i.addSelection(e): raise RuntimeError('No se pudo restaurar la seleccion anterior.')
            if not i.addSelection(entity) or self.selected()!=expected:
                raise RuntimeError('Fusion no acepto la entidad oculta.')
        except Exception as exc:
            i.clearSelection()
            for e in before:
                try: i.addSelection(e)
                except Exception: pass
            self.log('seleccion',exc)
            failure=True
        else:
            failure=False
        finally:
            s.busy=False; self.clear_hover(True)
        s.changed('knife_edges')
        if failure: s.say('Fusion no acepto la seleccion oculta. No se ha marcado ningun corte nuevo.')
    def preselect(self,args):
        if not self.active() or args.activeInput is None or args.activeInput.id!='knife_edges': return
        sel=args.selection
        if sel is None or sel.point is None: return
        p=self.s.app.activeViewport.modelToViewSpace(sel.point)
        if p is None: return
        if self.hover is not None and self.group is not None and self.group.isValid and self.cursor is not None and math.hypot(p.x-self.cursor[0],p.y-self.cursor[1])<=3.:
            if sel.entity==self.hover[0]:
                self.native=(sel.entity,p.x,p.y); self.clear_hover(); return
            if sel.entity not in self.selected():
                # Only reject the competing entity while the correct hidden
                # one is already shown. Never reject native body selection.
                args.isSelectable=False; return
        self.native=(sel.entity,p.x,p.y)
    def native_end(self,args):
        if self.native is not None and args.selection is not None and args.selection.entity==self.native[0]: self.native=None
    def attach(self):
        c=self.s.command
        for event,handler in ((c.mouseMove,SawPickMouse(self,'move')),(c.mouseDown,SawPickMouse(self,'press')),(c.mouseClick,SawPickMouse(self,'click')),(c.preSelect,SawPickFilter(self)),(c.preSelectEnd,SawPickFilter(self,'native_end')),(c.deactivate,SawPickDeactivate(self))):
            if not event.add(handler): raise RuntimeError('Evento de seleccion no disponible.')
            self.handlers.append((event,handler))

class SawPickMouse(adsk.core.MouseEventHandler):
    def __init__(self,picker,method): super().__init__(); self.picker=picker; self.method=method
    def notify(self,args):
        try:
            s=self.picker.s
            if s.graphics is not None and any(not b.isValid or not b.isVisible for b in s.sources):
                s.clear(); s.refresh()
            getattr(self.picker,self.method)(args)
        except Exception as exc: self.picker.clear_hover(True); self.picker.log(self.method,exc)

class SawPickFilter(adsk.core.SelectionEventHandler):
    def __init__(self,picker,method='preselect'): super().__init__(); self.picker=picker; self.method=method
    def notify(self,args):
        try: getattr(self.picker,self.method)(args)
        except Exception as exc: self.picker.log('preselect',exc)

class SawPickDeactivate(adsk.core.CommandEventHandler):
    def __init__(self,picker): super().__init__(); self.picker=picker
    def notify(self,args):
        self.picker.down=None; self.picker.cache_key=None; self.picker.native=None; self.picker.clear_hover(True)
        self.picker.s.clear()
        try: self.picker.s.refresh()
        except Exception: pass

class SawActivate(adsk.core.CommandEventHandler):
    def __init__(self,session): super().__init__(); self.session=session
    def notify(self,args):
        s=self.session
        if not s.closing and s.app.activeDocument==s.doc:
            try: s.redraw(s.pending_frame)
            except Exception as exc: s.events.append(diagnostic_error(exc)); s.clear()

class SawContinue(adsk.core.CustomEventHandler):
    def __init__(self): super().__init__()
    def notify(self,args):
        global _saw_next_doc, _saw_cleanup_phase
        app=adsk.core.Application.get()
        picks=list(_saw_pick_queue); _saw_pick_queue.clear()
        for picker,entity,before in picks:
            try: picker.commit(entity,before)
            except Exception as exc: picker.log('confirmacion',exc)
        # Two separate idle event passes: never reopen in the first cleanup pass.
        pending=list(_saw_cleanup_queue)
        for session in pending:
            try:
                if session.doc.isValid:
                    session.close_display()
                    session.clear()
                    if app.activeDocument==session.doc:
                        saw_clean_view(app,session.root,session.events)
            except Exception as exc: session.events.append(diagnostic_error(exc))
        if pending and _saw_cleanup_phase<2:
            _saw_cleanup_phase+=1
            if app.fireCustomEvent(_saw_reopen_id): return
        # The native cut transaction has finished. Only now invalidate the
        # renderer, and restore the user's original view before reopening.
        for session in pending:
            try:
                if session._j95_cut_started and session.doc.isValid and app.activeDocument==session.doc:
                    saw_reset_viewport(app,session.doc,session._j95_refresh_bodies,session.events)
                    session.aux_state['last_cut_events']=list(session.events)
                session._j95_refresh_bodies=[]
            except Exception as exc: session.events.append('Refresco diferido: '+diagnostic_error(exc))
        _saw_cleanup_phase=0; _saw_cleanup_queue.clear()
        doc=_saw_next_doc; _saw_next_doc=None
        if doc is None or not doc.isValid or app.activeDocument!=doc: return
        definition=app.userInterface.commandDefinitions.itemById('Roman_LDHconnectV2_Knife')
        if definition is not None:
            definition.execute()

class SawExecute(adsk.core.CommandEventHandler):
    def __init__(self,session): super().__init__(); self.session=session
    def notify(self,args):
        try: self.session.execute_native()
        except Exception as exc:
            self.session.events.append(traceback.format_exc())
            self.session.aux_state['last']='Error: '+diagnostic_error(exc)
            self.session.app.userInterface.messageBox('Error en SIERRA directa: '+str(exc)+'\nRevisa el documento de prueba antes de continuar.','LDHconnect '+VERSION)

class SawValidate(adsk.core.ValidateInputsEventHandler):
    def __init__(self,session): super().__init__(); self.session=session
    def notify(self,args):
        try:
            session=self.session
            args.areInputsValid=bool(
                (session.records and session.sources and all(session.valid_body(b) for b in session.sources)
                 and not session.body_input.selectionCount))
        except Exception as exc:
            args.areInputsValid=False
            self.session.events.append('Validacion SIERRA: '+diagnostic_error(exc))

class SawDestroy(adsk.core.CommandEventHandler):
    def __init__(self,session): super().__init__(); self.session=session
    def notify(self,args):
        global _saw_next_doc
        session=self.session
        session.closing=True
        session.close_display()
        session.clear()
        session.preview_parts=[]; session.pending_frame=None
        session._j60_preview_cache=[]; session._j60_preview_prefix=(); session._j60_registry=None
        try: session.app.activeViewport.refresh()
        except Exception as exc: session.events.append(diagnostic_error(exc))
        _saw_cleanup_queue.append(session)
        if session.reopen:
            _saw_next_doc=session.doc
        session.app.fireCustomEvent(_saw_reopen_id)


class SawOrganizeExecute(adsk.core.CommandEventHandler):
    def __init__(self,app,doc,design,models=False):
        super().__init__(); self.app=app; self.doc=doc; self.design=design; self.models=models
    def notify(self,args):
        try:
            if self.app.activeDocument!=self.doc or not self.design.isValid:
                raise RuntimeError('Ha cambiado el documento activo.')
            if self.models:
                report=saw_group_model_bodies(self.design.rootComponent,[])
                msg=saw_model_report_text(report)
            else:
                report=saw_group_aux_surfaces(self.design.rootComponent,[])
                msg=saw_aux_report_text(report)
            if report['errors']:
                msg+='\nFusion: '+str(self.app.version)+'\n'+'\n'.join(report['errors'][:5])
            self.app.activeViewport.refresh()
            self.app.userInterface.messageBox(msg,'LDHconnect '+VERSION)
        except Exception as exc:
            self.app.userInterface.messageBox('No se pudo organizar: '+diagnostic_error(exc),'LDHconnect '+VERSION)


# LDH native decals. No BRep bodies, sketches, mesh bodies or material overrides.
import tempfile, struct, zlib, hashlib, uuid
from functools import lru_cache

_STICKER_PREFIX = 'LDH PEGATINA | '
_STICKER_EDIT_ID = 'Roman_LDHconnectV2_StickerEdit'
_sticker_menu_handler = None
_sticker_menu_target = None
_sticker_continue_id = 'Roman_LDHconnectV2_StickerContinue_J76'
_sticker_continue_event = None
_sticker_continue_queue = None
_sticker_resume = None

class StickerContinue(adsk.core.CustomEventHandler):
    def __init__(self):super().__init__()
    def notify(self,args):
        global _sticker_continue_queue,_sticker_resume
        queued=_sticker_continue_queue;_sticker_continue_queue=None
        if queued is None:return
        doc,settings,attempt=queued
        app=adsk.core.Application.get();ui=app.userInterface
        try:
            if not doc.isValid or app.activeDocument!=doc:return
            active=ui.activeCommand
            if active in ('Roman_LDHconnectV2_Stickers',_STICKER_EDIT_ID) and attempt==0:
                # Wait until Fusion has completed destruction of the old command.
                _sticker_continue_queue=(doc,settings,1)
                if app.fireCustomEvent(_sticker_continue_id):return
                _sticker_continue_queue=None
                return
            if active not in ('','SelectCommand'):return
            definition=ui.commandDefinitions.itemById('Roman_LDHconnectV2_Stickers')
            if definition is None:return
            _sticker_resume=(doc,settings)
            if not definition.execute():_sticker_resume=None
        except Exception as exc:
            _sticker_resume=None
            app.log('LDH PEGATINAS continuar: '+str(exc))


def sticker_native_entity(entity):
    decal=adsk.fusion.Decal.cast(entity)
    if not decal or not decal.isValid:return None
    decal=getattr(decal,'nativeObject',None) or decal
    if not decal.isValid or decal.isDerived or not decal.name.startswith(_STICKER_PREFIX):return None
    return decal

def sticker_edit_index(items,entity):
    decal=sticker_native_entity(entity)
    if not decal:return None
    matches=[i for i,(_,d) in enumerate(items) if d.isValid and d==decal]
    return matches[0] if len(matches)==1 else None

def sticker_single_target(entities):
    # Never infer the target from its text/name or the face under it.
    if len(entities)!=1:return None
    return sticker_native_entity(entities[0])

class StickerMenu(adsk.core.MarkingMenuEventHandler):
    def __init__(self):super().__init__()
    def notify(self,args):
        global _sticker_menu_target
        _sticker_menu_target=None
        try:
            app=adsk.core.Application.get()
            decal=sticker_single_target(args.selectedEntities)
            if not decal or not app.activeDocument:return
            definition=app.userInterface.commandDefinitions.itemById(_STICKER_EDIT_ID)
            if not definition:return
            args.linearMarkingMenu.controls.addCommand(definition)
            _sticker_menu_target=(app.activeDocument,decal)
        except Exception as exc:
            _sticker_menu_target=None
            try:adsk.core.Application.get().log('LDH PEGATINAS menu: '+str(exc))
            except Exception:pass

class StickerOpenEdit(adsk.core.CommandEventHandler):
    def __init__(self,session,target):super().__init__();self.session=session;self.target=target;self.done=False
    def notify(self,args):
        if self.done:return
        self.done=True;s=self.session;s.busy=True
        try:
            idx=sticker_edit_index(s.items,self.target)
            if idx is None:raise ValueError('La pegatina seleccionada ya no esta disponible.')
            s.stop_follow();s.mode.listItems.item(1).isSelected=True
            s.target.listItems.item(idx+1).isSelected=True
            s.faces.clearSelectionFilter();s.faces.addSelectionFilter('Decals');s.faces.addSelectionFilter('PlanarFaces')
            s.load_existing();s.refresh();s.draw_fixed()
        except Exception as exc:
            s.context=None;s.following=False;s.clicked_pick=None
            s.help.text='No se pudo abrir la pegatina: '+str(exc)
        finally:s.busy=False

_STICKER_COLORS = {'Amarillo':'F5D342','Blanco':'FFFFFF','Rojo':'C62828','Azul':'1565C0','Verde':'64C88A'}
_STICKER_DEFAULTS = {'text':'T01','color':'Amarillo','width':60.0,'height':'40.0','angle':0.0,'auto':True,'auto_length':True,'left':0,'right':0}
_STICKER_ARROWS = ('','\u2190','\u2192','\u2191','\u2193')
_STICKER_MAX_RATIO = 256.
_STICKER_GLYPHS = {'A': [24, 'AAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAB9////////KAAAAAAAAAAAAAAAAAAAAADc////////iAAAAAAAAAAAAAAAAAAAAD7/////////5gMAAAAAAAAAAAAAAAAAAJ///////////0oAAAAAAAAAAAAAAAAADPP////k/////6sAAAAAAAAAAAAAAAAAYf////90xv////kSAAAAAAAAAAAAAAAAwf////wZZ/////9sAAAAAAAAAAAAAAAj/v///7YAEPj////NAAAAAAAAAAAAAACD/////1cAAKv/////LgAAAAAAAAAAAALh////8AgAAEz/////jwAAAAAAAAAAAEX/////mQAAAATp////6gUAAAAAAAAAAKX/////OwAAAACP/////1AAAAAAAAAAD/b//////////////////7EAAAAAAAAAZ/////////////////////sXAAAAAAAAyP////////////////////9zAAAAAAAo///////////////////////TAAAAAACJ/////5EAAAAAAAAAAOL/////NAAAAAPm/////z0AAAAAAAAAAJD/////lQAAAEv/////5wIAAAAAAAAAAD3/////7gcAAKz/////lQAAAAAAAAAAAALn/////1cAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAA'], 'B': [23, 'AAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAABs//////////705cKPPAAAAAAAAAAAAGz/////////////////uBAAAAAAAAAAbP//////////////////ugAAAAAAAABs////////////////////NQAAAAAAAGz/////1AAAAReA//////9yAAAAAAAAbP/////UAAAAAADR/////4UAAAAAAABs/////9QAAAAAANH/////bgAAAAAAAGz/////1AAAABZ8//////4lAAAAAAAAbP//////////////////iAAAAAAAAABs////////////////+2gAAAAAAAAAAGz/////////////////52AAAAAAAAAAbP///////////////////2EAAAAAAABs/////9QAAAANNbT/////6QoAAAAAAGz/////1AAAAAAACfj/////OwAAAAAAbP/////UAAAAAAAJ+f////9YAAAAAABs/////9QAAAAMNLT//////0YAAAAAAGz////////////////////3DQAAAAAAbP///////////////////34AAAAAAABs//////////////////mCAQAAAAAAAGz///////////3z37d4HwAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAA=='], 'C': [23, 'AAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAACd3s9zu++/ToVkNAAAAAAAAAAAAACiz/v////////////ByAAAAAAAAAABd9f///////////////8QAAAAAAAAAV/7/////////////////xAAAAAAAACP4///////TYyIIDShkwf/EAAAAAAAAqP//////mwQAAAAAAAAAO5YAAAAAAA/7/////8MDAAAAAAAAAAAAAAAAAAAAVP//////RgAAAAAAAAAAAAAAAAAAAAB8//////gGAAAAAAAAAAAAAAAAAAAAAJH/////4QAAAAAAAAAAAAAAAAAAAAAAkv/////gAAAAAAAAAAAAAAAAAAAAAAB8//////gGAAAAAAAAAAAAAAAAAAAAAFX//////0YAAAAAAAAAAAAAAAAAAAAAEPv/////wgIAAAAAAAAAAAAAAAAAAAAAqf//////lwQAAAAAAAAAO5UAAAAAAAAk+f//////0WEhBwwnZMD/xAAAAAAAAABb/v/////////////////EAAAAAAAAAABh9v///////////////8QAAAAAAAAAAAAqt/7////////////xcwAAAAAAAAAAAAAAKXm13e/88NWlXA0AAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAA=='], 'D': [25, 'AAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAGz///////348ODKqHYoAAAAAAAAAAAAAABs/////////////////747AAAAAAAAAAAAbP///////////////////HkAAAAAAAAAAGz/////////////////////gAAAAAAAAABs/////9QAAA0oYsj///////9JAAAAAAAAbP/////UAAAAAAAAcv//////0QEAAAAAAGz/////1AAAAAAAAACR//////84AAAAAABs/////9QAAAAAAAAAFPz/////fwAAAAAAbP/////UAAAAAAAAAADL/////6gAAAAAAGz/////1AAAAAAAAAAArv////+9AAAAAABs/////9QAAAAAAAAAAK//////vAAAAAAAbP/////UAAAAAAAAAADM/////6cAAAAAAGz/////1AAAAAAAAAAV/P////+AAAAAAABs/////9QAAAAAAAAAkv//////OQAAAAAAbP/////UAAAAAAAAcv//////0gIAAAAAAGz/////1AAADCdiyP///////0oAAAAAAABs/////////////////////4EAAAAAAAAAbP//////////////////+3kAAAAAAAAAAGz/////////////////vzoAAAAAAAAAAABs///////++vLiy6p5KQAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAA='], 'E': [21, 'AAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAbP/////////////////IAAAAAAAAbP/////////////////IAAAAAAAAbP/////////////////IAAAAAAAAbP/////////////////IAAAAAAAAbP/////UAAAAAAAAAAAAAAAAAAAAbP/////UAAAAAAAAAAAAAAAAAAAAbP/////UAAAAAAAAAAAAAAAAAAAAbP/////UAAAAAAAAAAAAAAAAAAAAbP////////////////9AAAAAAAAAbP////////////////9AAAAAAAAAbP////////////////9AAAAAAAAAbP////////////////9AAAAAAAAAbP/////UAAAAAAAAAAAAAAAAAAAAbP/////UAAAAAAAAAAAAAAAAAAAAbP/////UAAAAAAAAAAAAAAAAAAAAbP/////UAAAAAAAAAAAAAAAAAAAAbP//////////////////FAAAAAAAbP//////////////////FAAAAAAAbP//////////////////FAAAAAAAbP//////////////////FAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAA'], 'F': [21, 'AAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAbP/////////////////IAAAAAAAAbP/////////////////IAAAAAAAAbP/////////////////IAAAAAAAAbP/////////////////IAAAAAAAAbP/////UAAAAAAAAAAAAAAAAAAAAbP/////UAAAAAAAAAAAAAAAAAAAAbP/////UAAAAAAAAAAAAAAAAAAAAbP/////UAAAAAAAAAAAAAAAAAAAAbP////////////////9AAAAAAAAAbP////////////////9AAAAAAAAAbP////////////////9AAAAAAAAAbP////////////////9AAAAAAAAAbP/////UAAAAAAAAAAAAAAAAAAAAbP/////UAAAAAAAAAAAAAAAAAAAAbP/////UAAAAAAAAAAAAAAAAAAAAbP/////UAAAAAAAAAAAAAAAAAAAAbP/////UAAAAAAAAAAAAAAAAAAAAbP/////UAAAAAAAAAAAAAAAAAAAAbP/////UAAAAAAAAAAAAAAAAAAAAbP/////UAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAA'], 'G': [25, 'AAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAHnCp1+r69efGm1wWAAAAAAAAAAAAAAAjrPz/////////////+60TAAAAAAAAAABb8///////////////////LAAAAAAAAABX/f///////////////////ywAAAAAAAAi+P//////3nQxDwUVN3HE//8sAAAAAAAAqP//////pAkAAAAAAAAAACioKgAAAAAAD/v/////xgQAAAAAAAAAAAAAAAAAAAAAAFX//////0cAAAAAAAAAAAAAAAAAAAAAAAB8//////gGAAAAAAAAAAAAAAAAAAAAAAAAkf/////hAAAAAABI/////////+wAAAAAAJL/////4QAAAAAASP/////////sAAAAAAB8//////gGAAAAAEj/////////7AAAAAAAVf//////QwAAAABI/////////+wAAAAAABD7/////78CAAAAAAAAFP/////sAAAAAAAAqf//////lwQAAAAAABT/////7AAAAAAAACT5///////UaCcLBBBF/////+wAAAAAAAAAW/7////////////////////sAAAAAAAAAABh9v//////////////////7AAAAAAAAAAAACq3/v/////////////2ny8AAAAAAAAAAAAAACl5td3v/PHhvI5NCQAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAA='], 'H': [25, 'AAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAGz/////1AAAAAAAAABo/////9wAAAAAAABs/////9QAAAAAAAAAaP/////cAAAAAAAAbP/////UAAAAAAAAAGj/////3AAAAAAAAGz/////1AAAAAAAAABo/////9wAAAAAAABs/////9QAAAAAAAAAaP/////cAAAAAAAAbP/////UAAAAAAAAAGj/////3AAAAAAAAGz/////1AAAAAAAAABo/////9wAAAAAAABs/////9QAAAAAAAAAaP/////cAAAAAAAAbP//////////////////////3AAAAAAAAGz//////////////////////9wAAAAAAABs///////////////////////cAAAAAAAAbP//////////////////////3AAAAAAAAGz/////1AAAAAAAAABo/////9wAAAAAAABs/////9QAAAAAAAAAaP/////cAAAAAAAAbP/////UAAAAAAAAAGj/////3AAAAAAAAGz/////1AAAAAAAAABo/////9wAAAAAAABs/////9QAAAAAAAAAaP/////cAAAAAAAAbP/////UAAAAAAAAAGj/////3AAAAAAAAGz/////1AAAAAAAAABo/////9wAAAAAAABs/////9QAAAAAAAAAaP/////cAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAA='], 'I': [12, 'AAAAAAAAAAAAAAAAAAAAbP/////UAAAAAAAAbP/////UAAAAAAAAbP/////UAAAAAAAAbP/////UAAAAAAAAbP/////UAAAAAAAAbP/////UAAAAAAAAbP/////UAAAAAAAAbP/////UAAAAAAAAbP/////UAAAAAAAAbP/////UAAAAAAAAbP/////UAAAAAAAAbP/////UAAAAAAAAbP/////UAAAAAAAAbP/////UAAAAAAAAbP/////UAAAAAAAAbP/////UAAAAAAAAbP/////UAAAAAAAAbP/////UAAAAAAAAbP/////UAAAAAAAAbP/////UAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAA'], 'J': [12, 'AAAAAAAAAAAAAAAAAAAAbP/////UAAAAAAAAbP/////UAAAAAAAAbP/////UAAAAAAAAbP/////UAAAAAAAAbP/////UAAAAAAAAbP/////UAAAAAAAAbP/////UAAAAAAAAbP/////UAAAAAAAAbP/////UAAAAAAAAbP/////UAAAAAAAAbP/////UAAAAAAAAbP/////UAAAAAAAAbP/////UAAAAAAAAbP/////UAAAAAAAAbP/////UAAAAAAAAbP/////UAAAAAAAAbP/////UAAAAAAAAbP/////UAAAAAAAAcv/////QAAAAAAAAkv////++AAAAAAAK5f////+cAAAACzjA//////9bAAAA/////////+UHAAAA/////////EgAAAAA///////oSQAAAAAA/vHcq2IJAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAA'], 'K': [24, 'AAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAbP/////UAAAAAAAAL+r/////4CIAAAAAbP/////UAAAAAAA17v/////bHgAAAAAAbP/////UAAAAADzx/////9YZAAAAAAAAbP/////UAAAAQ/X/////0BUAAAAAAAAAbP/////UAABL9//////KEQAAAAAAAAAAbP/////UAFP6/////8QOAAAAAAAAAAAAbP/////UW/z/////vQsAAAAAAAAAAAAAbP/////2/f////+2CAAAAAAAAAAAAAAAbP///////////68GAAAAAAAAAAAAAAAAbP//////////6gwAAAAAAAAAAAAAAAAAbP///////////7kJAAAAAAAAAAAAAAAAbP////////////++CwAAAAAAAAAAAAAAbP/////dvf//////xA4AAAAAAAAAAAAAbP/////UCbj//////8kQAAAAAAAAAAAAbP/////UAAex///////OEwAAAAAAAAAAbP/////UAAAFq///////0hYAAAAAAAAAbP/////UAAAAA6X//////9YZAAAAAAAAbP/////UAAAAAAKe///////bHQAAAAAAbP/////UAAAAAAABl///////3yEAAAAAbP/////UAAAAAAAAAI///////+IkAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAA'], 'L': [20, 'AAAAAAAAAAAAAAAAAAAAAAAAAAAAAABs/////9QAAAAAAAAAAAAAAAAAAGz/////1AAAAAAAAAAAAAAAAAAAbP/////UAAAAAAAAAAAAAAAAAABs/////9QAAAAAAAAAAAAAAAAAAGz/////1AAAAAAAAAAAAAAAAAAAbP/////UAAAAAAAAAAAAAAAAAABs/////9QAAAAAAAAAAAAAAAAAAGz/////1AAAAAAAAAAAAAAAAAAAbP/////UAAAAAAAAAAAAAAAAAABs/////9QAAAAAAAAAAAAAAAAAAGz/////1AAAAAAAAAAAAAAAAAAAbP/////UAAAAAAAAAAAAAAAAAABs/////9QAAAAAAAAAAAAAAAAAAGz/////1AAAAAAAAAAAAAAAAAAAbP/////UAAAAAAAAAAAAAAAAAABs/////9QAAAAAAAAAAAAAAAAAAGz//////////////////xQAAAAAbP//////////////////FAAAAABs//////////////////8UAAAAAGz//////////////////xQAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAA=='], 'M': [30, 'AAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAbP///////3sAAAAAAAAAAKH///////9IAAAAAAAAbP///////+YGAAAAAAAAGPn///////9IAAAAAAAAbP////////9dAAAAAAAAgv////////9IAAAAAAAAbP/////////NAAAAAAAI6v////////9IAAAAAAAAbP//////////PgAAAABk//////////9IAAAAAAAAbP/////l////rgAAAADU////5f////9IAAAAAAAAbP////+V5f///SEAAEb////FtP////9IAAAAAAAAbP////+Qev///48AALf///9VtP////9IAAAAAAAAbP////+QE/b///IOKf7//+ADtP////9IAAAAAAAAbP////+QAJj///9wmf///3MAtP////9IAAAAAAAAbP////+QACj+///h9v//8w8AtP////9IAAAAAAAAbP////+QAAC3////////kgAAtP////9IAAAAAAAAbP////+QAABG///////9JAAAtP////9IAAAAAAAAbP////+QAAAA1f////+xAAAAtP////9IAAAAAAAAbP////+QAAAAZf////9AAAAAtP////9IAAAAAAAAbP////+QAAAACOv//9AAAAAAtP////9IAAAAAAAAbP////+QAAAAAAAAAAAAAAAAtP////9IAAAAAAAAbP////+QAAAAAAAAAAAAAAAAtP////9IAAAAAAAAbP////+QAAAAAAAAAAAAAAAAtP////9IAAAAAAAAbP////+QAAAAAAAAAAAAAAAAtP////9IAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAA'], 'N': [25, 'AAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAGz//////7gAAAAAAAAg/////9wAAAAAAABs////////QwAAAAAAIP/////cAAAAAAAAbP///////8wBAAAAACD/////3AAAAAAAAGz/////////WAAAAAAg/////9wAAAAAAABs/////////9wFAAAAIP/////cAAAAAAAAbP//////////bQAAACD/////3AAAAAAAAGz/////3P///+oNAAAg/////9wAAAAAAABs/////5DG////ggAAIP/////cAAAAAAAAbP////+QPf////QYACD/////3AAAAAAAAGz/////kACy////lwAg/////9wAAAAAAABs/////5AAK/z///smIP/////cAAAAAAAAbP////+QAACd////rCD/////3AAAAAAAAGz/////kAAAHPb///9X/////9wAAAAAAABs/////5AAAACI////3P/////cAAAAAAAAbP////+QAAAAEO3/////////3AAAAAAAAGz/////kAAAAABz/////////9wAAAAAAABs/////5AAAAAAB+H////////cAAAAAAAAbP////+QAAAAAABe////////3AAAAAAAAGz/////kAAAAAAAAtH//////9wAAAAAAABs/////5AAAAAAAABJ///////cAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAA='], 'O': [26, 'AAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAk2SzOb49OHChTkAAAAAAAAAAAAAAAAAAFTb/////////////8MzAAAAAAAAAAAAAAGS//////////////////hiAAAAAAAAAAAAhv////////////////////1PAAAAAAAAADz///////qOLwkOPKj///////ASAAAAAAAAvv/////9TAAAAAAAAHr//////4UAAAAAABj//////5cAAAAAAAAAAcf/////3wAAAAAAW///////MAAAAAAAAAAAYP//////IgAAAAB///////UCAAAAAAAAAAAo//////9FAAAAAJL/////3wAAAAAAAAAAABD//////1kAAAAAk//////fAAAAAAAAAAAAEf//////WQAAAAB///////QCAAAAAAAAAAAo//////9FAAAAAFv//////y8AAAAAAAAAAGD//////yIAAAAAGf//////lQAAAAAAAAAAxf/////fAAAAAAAAvv/////9SQAAAAAAAHf//////4UAAAAAAAA9///////6jC4IDTum///////xEgAAAAAAAACH/////////////////////U8AAAAAAAAAAAGT//////////////////hjAAAAAAAAAAAAAABV3P/////////////FNAAAAAAAAAAAAAAAAAACTpTN5/j148OHOQAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAA=='], 'P': [23, 'AAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAABs///////////87tKeSgIAAAAAAAAAAGz/////////////////zCkAAAAAAAAAbP//////////////////6SIAAAAAAABs////////////////////swAAAAAAAGz/////1AAAARdc6f/////9FgAAAAAAbP/////UAAAAAABO//////9IAAAAAABs/////9QAAAAAABn//////1oAAAAAAGz/////1AAAAAAATv//////SAAAAAAAbP/////UAAAAFlvp//////0WAAAAAABs////////////////////swAAAAAAAGz//////////////////+kiAAAAAAAAbP/////////////////MKQAAAAAAAABs///////////879KfSwMAAAAAAAAAAGz/////1AAAAAAAAAAAAAAAAAAAAAAAbP/////UAAAAAAAAAAAAAAAAAAAAAABs/////9QAAAAAAAAAAAAAAAAAAAAAAGz/////1AAAAAAAAAAAAAAAAAAAAAAAbP/////UAAAAAAAAAAAAAAAAAAAAAABs/////9QAAAAAAAAAAAAAAAAAAAAAAGz/////1AAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAA=='], 'Q': [26, 'AAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAkySzOb49ePEiD4AAAAAAAAAAAAAAAAAAFLZ/////////////8s8AAAAAAAAAAAAAAGP//////////////////twAAAAAAAAAAAAg/////////////////////9bAAAAAAAAADr///////qOLwkOPKj///////UXAAAAAAAAvP/////9TAAAAAAAAHr//////40AAAAAABf//////5cAAAAAAAAAAcf/////4wAAAAAAWv//////MAAAAAAAAAAAYP//////JQAAAAB+//////UCAAAAAAAAAAAo//////9GAAAAAJL/////3wAAAAAAAAAAABD//////1oAAAAAkv/////eAAAAAAAAAAAAEf//////WwAAAAB///////MBAAAAAAAAAAAo//////9IAAAAAFz//////ysAAAAAAAAAAGD//////x0AAAAAGv//////jQAAAAAAAAAAxf/////ZAAAAAAAAwP/////6PwAAAAAAAHf//////3cAAAAAAAA////////3hSsIDTum///////jCwAAAAAAAACK////////////////////+DwAAAAAAAAAAAKW/////////////////+9FAAAAAAAAAAAAAABV2v////////////6qHQAAAAAAAAAAAAAAAAACS5DK5ff/////7B8AAAAAAAAAAAAAAAAAAAAAAAAAAC7z////0w0AAAAAAAAAAAAAAAAAAAAAAAAAAE39////tAIAAAAAAAAAAAAAAAAAAAAAAAAAAHb/////jQAAAAAAAAAAAAAAAAAAAAAAAAAAAJ7/////ZAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAA=='], 'R': [24, 'AAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAbP//////////9eXAhi0AAAAAAAAAAAAAbP////////////////6WAwAAAAAAAAAAbP//////////////////igAAAAAAAAAAbP//////////////////+g8AAAAAAAAAbP/////UAAALMrj//////0oAAAAAAAAAbP/////UAAAAAA/8/////2AAAAAAAAAAbP/////UAAAAAADm/////0wAAAAAAAAAbP/////UAAAAABD9/////yMAAAAAAAAAbP/////UAAALMrj/////sgAAAAAAAAAAbP/////////////////XHAAAAAAAAAAAbP//////////////8IgSAAAAAAAAAAAAbP//////////////8osGAAAAAAAAAAAAbP////////////////+xAQAAAAAAAAAAbP/////UAAYsqf//////bQAAAAAAAAAAbP/////UAAAAAbD/////7REAAAAAAAAAbP/////UAAAAABnz/////4wAAAAAAAAAbP/////UAAAAAACB//////gfAAAAAAAAbP/////UAAAAAAAM6f////+jAAAAAAAAbP/////UAAAAAAAAbP/////+MAAAAAAAbP/////UAAAAAAAABdz/////ugAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAA'], 'S': [22, 'AAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAUif0+/89+jMqHlBCAAAAAAAAAAAHMT//////////////8UAAAAAAAAAC9v////////////////IAAAAAAAAAH3/////////////////yAAAAAAAAADP/////7U/FAUXRonk/8gAAAAAAAAA8f///+wEAAAAAAAAAlafAAAAAAAAAPL////fAAAAAAAAAAAAAAAAAAAAAADH/////54kAAAAAAAAAAAAAAAAAAAAZP///////+CyiVUZAAAAAAAAAAAAAAGl/////////////sZWAAAAAAAAAAAAAGPe/////////////7AGAAAAAAAAAAAAATt+tOP/////////hAAAAAAAAAAAAAAAAAAAGF7W/////+gAAAAAAAAAAAAAAAAAAAAAHP//////EQAAAAAAqWYKAAAAAAAAABb+/////w8AAAAAAND/9KhjLhEEFEnL/////+8AAAAAAADQ//////////////////+hAAAAAAAA0P/////////////////wIAAAAAAAAH7o///////////////YMgAAAAAAAAAAAzp7r9Tt+vrt0KFTBQAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAA='], 'T': [21, 'AAAAAAAAAAAAAAAAAAAAAAAAAAAAANz///////////////////////QAANz///////////////////////QAANz///////////////////////QAANz///////////////////////QAAAAAAAAAABT//////zAAAAAAAAAAAAAAAAAAABT//////zAAAAAAAAAAAAAAAAAAABT//////zAAAAAAAAAAAAAAAAAAABT//////zAAAAAAAAAAAAAAAAAAABT//////zAAAAAAAAAAAAAAAAAAABT//////zAAAAAAAAAAAAAAAAAAABT//////zAAAAAAAAAAAAAAAAAAABT//////zAAAAAAAAAAAAAAAAAAABT//////zAAAAAAAAAAAAAAAAAAABT//////zAAAAAAAAAAAAAAAAAAABT//////zAAAAAAAAAAAAAAAAAAABT//////zAAAAAAAAAAAAAAAAAAABT//////zAAAAAAAAAAAAAAAAAAABT//////zAAAAAAAAAAAAAAAAAAABT//////zAAAAAAAAAAAAAAAAAAABT//////zAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAA'], 'U': [25, 'AAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAGz/////1AAAAAAAABj//////ywAAAAAAABs/////9QAAAAAAAAY//////8sAAAAAAAAbP/////UAAAAAAAAGP//////LAAAAAAAAGz/////1AAAAAAAABj//////ywAAAAAAABs/////9QAAAAAAAAY//////8sAAAAAAAAbP/////UAAAAAAAAGP//////LAAAAAAAAGz/////1AAAAAAAABj//////ywAAAAAAABs/////9QAAAAAAAAY//////8sAAAAAAAAbP/////UAAAAAAAAGP//////LAAAAAAAAGz/////1AAAAAAAABj//////ywAAAAAAABs/////9QAAAAAAAAY//////8sAAAAAAAAav/////VAAAAAAAAGf//////KgAAAAAAAFz/////4AAAAAAAACX//////xsAAAAAAABH//////wKAAAAAABL//////0IAAAAAAAAEv7/////YQAAAAAApv/////QAAAAAAAAAADF//////NkFQQijf//////hAAAAAAAAAAATv//////////////////9RcAAAAAAAAAAACX/////////////////lcAAAAAAAAAAAAAAnr4////////////6EsAAAAAAAAAAAAAAAAAFnWz4PP879ilXgcAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAA='], 'V': [24, 'AAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAKz/////mgAAAAAAAAAAAATq/////1cAAEv/////8AgAAAAAAAAAAE3/////7gcAAAPm/////1cAAAAAAAAAAKv/////lQAAAACJ/////7UAAAAAAAAAEPj/////NAAAAAAo//////sXAAAAAAAAZv/////TAAAAAAAAyP////9xAAAAAAAAxP////9zAAAAAAAAZ//////PAAAAAAAi//////sXAAAAAAAAD/b/////LAAAAAB//////7EAAAAAAAAAAKX/////iwAAAADb/////1AAAAAAAAAAAEX/////5QMAADv/////6gUAAAAAAAAAAALh/////0cAAJn/////jwAAAAAAAAAAAACD/////6UAB+7/////LgAAAAAAAAAAAAAj/v////UNVP/////NAAAAAAAAAAAAAAAAwf////9hsv////9sAAAAAAAAAAAAAAAAYf/////O+v////kSAAAAAAAAAAAAAAAADPP//////////6sAAAAAAAAAAAAAAAAAAJ///////////0oAAAAAAAAAAAAAAAAAAD7/////////5gMAAAAAAAAAAAAAAAAAAADc////////iAAAAAAAAAAAAAAAAAAAAAB8////////KAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAA'], 'W': [33, 'AAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAA/9////9wcAAAAAADf//////xoAAAAAAB7/////5AAAAADP/////z0AAAAAAHX//////1gAAAAAAF3/////pwAAAACR/////3sAAAAAALL//////5UAAAAAAJv/////aQAAAABT/////7kAAAAAAe7//////9MAAAAAANn/////LAAAAAAV//////MEAAAALv////3///4SAAAAF//////sAQAAAAAA1v////82AAAAa////6j///9OAAAAVf////+wAAAAAAAAmP////90AAAAqf//+TP///+MAAAAk/////9zAAAAAAAAWv////+yAAAA5v//xQDq///KAAAA0f////81AAAAAAAAG//////uAQAk////hwCt///7CwAQ/f////MEAAAAAAAAAN7/////LgBi////SgBv////RQBN/////7oAAAAAAAAAAJ//////bQCg///9DwAx////gwCL/////3wAAAAAAAAAAGH/////qwDd///PAAAC7///wADJ/////z8AAAAAAAAAACP/////6Bv///+RAAAAtP//9xL7////+QgAAAAAAAAAAADk/////4D///9TAAAAdv///4H/////xAAAAAAAAAAAAACn/////+7///8XAAAAN////+7/////hgAAAAAAAAAAAABo/////////9gAAAAABPT/////////SAAAAAAAAAAAAAAq/////////5sAAAAAALv////////8DgAAAAAAAAAAAAAA6v///////10AAAAAAHz////////NAAAAAAAAAAAAAAAArv///////yAAAAAAAD7///////+QAAAAAAAAAAAAAAAAb///////4gAAAAAAAAf3//////9SAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAA'], 'X': [24, 'AAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAbR/////6gAAAAAAAAAJvX/////ZgAAAAAt+P////9aAAAAAAAEyf////+0AAAAAAAAdP/////vHAAAAAB//////+sYAAAAAAAAAsD/////vAEAADT7/////1IAAAAAAAAAAB/x/////28ACdf/////oAAAAAAAAAAAAABf//////cpkv/////gDgAAAAAAAAAAAAAArf/////f/v////0/AAAAAAAAAAAAAAAAFOj//////////4sAAAAAAAAAAAAAAAAAAEv/////////0gcAAAAAAAAAAAAAAAAAAACg////////MAAAAAAAAAAAAAAAAAAAAAnX////////cAAAAAAAAAAAAAAAAAAAAJP/////////9yoAAAAAAAAAAAAAAAAARf7//////////84FAAAAAAAAAAAAAAAR5P////+d6P////+FAAAAAAAAAAAAAACn/////9QHTP/////8OgAAAAAAAAAAAFn/////+jAAAJj/////3AsAAAAAAAAAG+7/////eQAAAAva/////5oAAAAAAAABu//////EAgAAAAA3+/////9LAAAAAABu//////MiAAAAAAAAgP/////oFAAAACj2/////2QAAAAAAAAABMn/////rgAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAA'], 'Y': [22, 'AAAAAAAAAAAAAAAAAAAAAAAAAAAAAA/j/////8gCAAAAAAAAAIz//////DgARv//////cgAAAAAAADb8/////4kAAACa//////YjAAAAAAbU/////9UHAAAADeD/////vwEAAACC//////w1AAAAAABD/v////9oAAAu+v////+FAAAAAAAAAJb/////8h0DzP/////TBgAAAAAAAAAL3v////+2eP/////7MgAAAAAAAAAAAD/+//////3/////gQAAAAAAAAAAAAAAkv//////////zwUAAAAAAAAAAAAAAArb////////+i8AAAAAAAAAAAAAAAAAPP3//////30AAAAAAAAAAAAAAAAAAACc/////9wEAAAAAAAAAAAAAAAAAAAAgP/////EAAAAAAAAAAAAAAAAAAAAAID/////xAAAAAAAAAAAAAAAAAAAAACA/////8QAAAAAAAAAAAAAAAAAAAAAgP/////EAAAAAAAAAAAAAAAAAAAAAID/////xAAAAAAAAAAAAAAAAAAAAACA/////8QAAAAAAAAAAAAAAAAAAAAAgP/////EAAAAAAAAAAAAAAAAAAAAAID/////xAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAA='], 'Z': [22, 'AAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAbP////////////////////+8AAAAAGz/////////////////////vAAAAABs/////////////////////7wAAAAAbP////////////////////9jAAAAAAAAAAAAAAAAAAA++f////+KAAAAAAAAAAAAAAAAAAAk7P////+vAgAAAAAAAAAAAAAAAAAR2P/////NCgAAAAAAAAAAAAAAAAAFvf/////kGgAAAAAAAAAAAAAAAAAAnP/////0MQAAAAAAAAAAAAAAAAAAdf/////9TgAAAAAAAAAAAAAAAAAAUP3/////cgAAAAAAAAAAAAAAAAAAMvT/////mQAAAAAAAAAAAAAAAAAAG+X/////uwQAAAAAAAAAAAAAAAAAC83/////1hAAAAAAAAAAAAAAAAAAAq//////6yIAAAAAAAAAAAAAAAAAAIv/////+DwAAAAAAAAAAAAAAAAAAGL//////////////////////wwAAAC8//////////////////////8MAAAAvP//////////////////////DAAAALz//////////////////////wwAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAA='], '0': [21, 'AAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAADW+75Pjv1ZU6AAAAAAAAAAAAAABO6P//////////pwsAAAAAAAAAAFb8/////////////8UIAAAAAAAAHvH///////////////+LAAAAAAAAm//////lRwkdmf/////8GgAAAAAM9P////9IAAAAAcv/////fAAAAABD/////+0BAAAAAHT/////vgAAAAB3/////8EAAAAAAEX/////8QAAAACR/////6gAAAAAAC3//////wwAAACg/////58AAAAAACP//////xwAAACh/////58AAAAAACX//////xsAAACR/////6kAAAAAAC7//////wwAAAB3/////8IAAAAAAEf/////8gAAAABE/////+8BAAAAAHf/////vwAAAAAM9P////9KAAAAAtD/////fAAAAAAAnP/////lRwgcnP/////8GwAAAAAAH/P///////////////+OAAAAAAAAAFn8/////////////8gJAAAAAAAAAABR6v//////////qwwAAAAAAAAAAAAADnG85fnw1pc7AAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAA'], '1': [21, 'AAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAABJIfrTp/////+gAAAAAAAAAAAAAANj//////////+gAAAAAAAAAAAAAANj//////////+gAAAAAAAAAAAAAANj//////////+gAAAAAAAAAAAAAAMW4g00n/////+gAAAAAAAAAAAAAAAAAAAAQ/////+gAAAAAAAAAAAAAAAAAAAAQ/////+gAAAAAAAAAAAAAAAAAAAAQ/////+gAAAAAAAAAAAAAAAAAAAAQ/////+gAAAAAAAAAAAAAAAAAAAAQ/////+gAAAAAAAAAAAAAAAAAAAAQ/////+gAAAAAAAAAAAAAAAAAAAAQ/////+gAAAAAAAAAAAAAAAAAAAAQ/////+gAAAAAAAAAAAAAAAAAAAAQ/////+gAAAAAAAAAAAAAAAAAAAAQ/////+gAAAAAAAAAAAAAAAAAAAAQ/////+gAAAAAAAAAAAAAALj/////////////////kAAAAAAAALj/////////////////kAAAAAAAALj/////////////////kAAAAAAAALj/////////////////kAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAA'], '2': [21, 'AAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAADkF3rNHs+frsypQ7AAAAAAAAAAAAvP//////////////sxIAAAAAAAAAvP///////////////88GAAAAAAAAvP////////////////9xAAAAAAAAq7R3QCYODTat///////CAAAAAAAAAAAAAAAAAAABuf/////fAAAAAAAAAAAAAAAAAAAAbv/////LAAAAAAAAAAAAAAAAAAAAlf////+OAAAAAAAAAAAAAAAAAAA5+P////cfAAAAAAAAAAAAAAAAAEzz/////l4AAAAAAAAAAAAAAAAAbfz////+aQAAAAAAAAAAAAAAAAKP//////dVAAAAAAAAAAAAAAAACrD/////6TcAAAAAAAAAAAAAAAAXyv/////WIQAAAAAAAAAAAAAAACrg/////70QAAAAAAAAAAAAAAAAQ/D/////nwUAAAAAAAAAAAAAAAAAyP//////////////////DAAAAAAAyP//////////////////DAAAAAAAyP//////////////////DAAAAAAAyP//////////////////DAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAA'], '3': [21, 'AAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAS5sqc3i9/jrzZ9TBAAAAAAAAAAAQP//////////////2zIAAAAAAAAAQP///////////////+4bAAAAAAAAQP////////////////+FAAAAAAAAPch+PiMKDS2L/v////+4AAAAAAAAAAAAAAAAAAAAof////+1AAAAAAAAAAAAAAAAAAAAov////+HAAAAAAAAAAAAAAAACiuH/v////EXAAAAAAAAAAAAoP//////////1y4AAAAAAAAAAAAAoP////////+oEQAAAAAAAAAAAAAAoP//////////9mMAAAAAAAAAAAAAoP////////////9rAAAAAAAAAAAAAAABCydm4P/////sBAAAAAAAAAAAAAAAAAAAKP//////LgAAAAAAAAAAAAAAAAAAJv//////NwAAAAAf1pVUMBkFDidq3//////+FwAAAAAg//////////////////+8AAAAAAAg/////////////////+0lAAAAAAAg////////////////vSIAAAAAAAAAJ2Siyt/z+/HeuIIzAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAA'], '4': [21, 'AAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAADN3//////0gAAAAAAAAAAAAAAAAAnf///////0gAAAAAAAAAAAAAAABQ/////////0gAAAAAAAAAAAAAABfr/////////0gAAAAAAAAAAAAAALX//+XD/////0gAAAAAAAAAAAAAav///UKw/////0gAAAAAAAAAAAAn9f//hgCw/////0gAAAAAAAAAAATL///IBACw/////0gAAAAAAAAAAIT///EiAACw/////0gAAAAAAAAAOvz//1oAAACw/////0gAAAAAAAAM3f//oQAAAACw/////0gAAAAAAACT///bDAAAAACw/////0gAAAAAAAC8/////////////////////zQAAAC8/////////////////////zQAAAC8/////////////////////zQAAAC8/////////////////////zQAAAAAAAAAAAAAAACw/////0gAAAAAAAAAAAAAAAAAAACw/////0gAAAAAAAAAAAAAAAAAAACw/////0gAAAAAAAAAAAAAAAAAAACw/////0gAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAA'], '5': [21, 'AAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAACP////////////////8MAAAAAAAACP////////////////8MAAAAAAAACP////////////////8MAAAAAAAACP////////////////8MAAAAAAAACP////8sAAAAAAAAAAAAAAAAAAAACP////8sAAAAAAAAAAAAAAAAAAAACP/////E5/rw2KJNAgAAAAAAAAAACP//////////////yyUAAAAAAAAACP///////////////+YfAAAAAAAACP////////////////+zAAAAAAAAB9aKTywSCyqB8v//////IgAAAAAAAAAAAAAAAAAAOP7/////YgAAAAAAAAAAAAAAAAAAAM3/////fQAAAAAAAAAAAAAAAAAAAM7/////ewAAAAAAAAAAAAAAAAAAOP7/////XgAAAAAAwa5xPSQOCyqB8v/////+GQAAAAAA2P////////////////+fAAAAAAAA2P///////////////9ERAAAAAAAA2P//////////////pBIAAAAAAAAAFEyFudLl9/jowogqAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAA'], '6': [21, 'AAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAZbpNnv+ePLnFIOAAAAAAAAAAAATd////////////+kAAAAAAAAAABw/v////////////+kAAAAAAAAAEv+//////////////+kAAAAAAAACen/////yVgeBhAsVZuRAAAAAAAAaf////+mAwAAAAAAAAAAAAAAAAAAwf////cifM709dueNQAAAAAAAAAG9////+nk/////////5QEAAAAAAAl//////////////////+ZAAAAAAA3////////////////////PgAAAAA////////+eBoPUOn/////pQAAAAAx//////+rAAAAAGP/////3wAAAAAb//////9wAAAAACn/////9QAAAAAA6f////9wAAAAACn/////6gAAAAAAqv////+rAAAAAGP/////xgAAAAAARv/////+dxkOT+n/////fAAAAAAAAb7////////////////vEQAAAAAAAB/k//////////////xKAAAAAAAAAAAfyf//////////50UAAAAAAAAAAAAAAVGl3fT45bVpCgAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAA'], '7': [21, 'AAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAg////////////////////QAAAAAAg////////////////////QAAAAAAg////////////////////PwAAAAAg///////////////////tCwAAAAAAAAAAAAAAAAAAif////+BAAAAAAAAAAAAAAAAAAAP8f////YUAAAAAAAAAAAAAAAAAAB6/////5MAAAAAAAAAAAAAAAAAAAjp/////CAAAAAAAAAAAAAAAAAAAGv/////pQAAAAAAAAAAAAAAAAAABN7/////LwAAAAAAAAAAAAAAAAAAXP////+3AAAAAAAAAAAAAAAAAAAB0v////8/AAAAAAAAAAAAAAAAAABN/////8gAAAAAAAAAAAAAAAAAAADE/////1EAAAAAAAAAAAAAAAAAAD7/////2AIAAAAAAAAAAAAAAAAAALb/////YwAAAAAAAAAAAAAAAAAAL//////lBgAAAAAAAAAAAAAAAAAAp/////91AAAAAAAAAAAAAAAAAAAi/P////AOAAAAAAAAAAAAAAAAAACY/////4cAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAA'], '8': [21, 'AAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAEV6XU8Pv25b+AJAAAAAAAAAAAAC/a////////////+4UBAAAAAAAAGO3///////////////99AAAAAAAAh//////////////////0CgAAAAAAxP/////QOAkYf///////OwAAAAAAzf////8/AAAAAMr/////RAAAAAAAqf////8+AAAAAMv/////IAAAAAAARf/////ONwkXf/////+6AAAAAAAAAIT//////////////9cgAAAAAAAAAABDvf/////////seg4AAAAAAAAAAB2e8///////////zFUAAAAAAAAAM+7///////////////+VAAAAAAAB1v////+TJgcUUeb/////TAAAAAAu/////88AAAAAAFv/////ogAAAABG/////84AAAAAAFv/////uQAAAAAx//////+TJgcTUeX/////pAAAAAAD6P//////////////////XwAAAAAAX//////////////////OBQAAAAAAAGTx/////////////7kUAAAAAAAAAAATa7Da8vz46cWQOwAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAA'], '9': [21, 'AAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAOJjU8PnmwHYSAAAAAAAAAAAAAA+s///////////uXAAAAAAAAAAACsz//////////////mkAAAAAAAAAkf////////////////gsAAAAAAAS+f////+XIAxA2f////+tAAAAAABX/////88BAAAAO//////7FwAAAAB7/////5QAAAAAA/r/////UwAAAACG/////5QAAAAAA/r/////hQAAAABx/////84AAAAAOf//////nAAAAAA4//////+THws+1///////qgAAAAAB0f//////////////////ogAAAAAAOfj/////////////////kAAAAAAAAEXs/////////s7/////aAAAAAAAAAAResbu+uWnN57/////KwAAAAAAAAAAAAAAAAAAQ/v////SAAAAAAAAMsd3OBsEDzqS+f////9cAAAAAAAANP///////////////7IAAAAAAAAANP//////////////xREAAAAAAAAANP////////////qSCAAAAAAAAAAAATV/v9vy9+TAeyAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAA'], ' ': [12, 'AAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAA'], 'Á': [24, 'AAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAt+f//kgAAAAAAAAAAAAAAAAAAAAAAAAXO//+ZAQAAAAAAAAAAAAAAAAAAAAAAAIH//58BAAAAAAAAAAAAAAAAAAAAAAAAMvv/pgIAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAB9////////KAAAAAAAAAAAAAAAAAAAAADc////////iAAAAAAAAAAAAAAAAAAAAD7/////////5gMAAAAAAAAAAAAAAAAAAJ///////////0oAAAAAAAAAAAAAAAAADPP////k/////6sAAAAAAAAAAAAAAAAAYf////90xv////kSAAAAAAAAAAAAAAAAwf////wZZ/////9sAAAAAAAAAAAAAAAj/v///7YAEPj////NAAAAAAAAAAAAAACD/////1cAAKv/////LgAAAAAAAAAAAALh////8AgAAEz/////jwAAAAAAAAAAAEX/////mQAAAATp////6gUAAAAAAAAAAKX/////OwAAAACP/////1AAAAAAAAAAD/b//////////////////7EAAAAAAAAAZ/////////////////////sXAAAAAAAAyP////////////////////9zAAAAAAAo///////////////////////TAAAAAACJ/////5EAAAAAAAAAAOL/////NAAAAAPm/////z0AAAAAAAAAAJD/////lQAAAEv/////5wIAAAAAAAAAAD3/////7gcAAKz/////lQAAAAAAAAAAAALn/////1cAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAA'], 'É': [21, 'AAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAADP7//+LAAAAAAAAAAAAAAAAAAAAB9T//5EAAAAAAAAAAAAAAAAAAAAAif//mAAAAAAAAAAAAAAAAAAAAAA4/P+eAQAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAbP/////////////////IAAAAAAAAbP/////////////////IAAAAAAAAbP/////////////////IAAAAAAAAbP/////////////////IAAAAAAAAbP/////UAAAAAAAAAAAAAAAAAAAAbP/////UAAAAAAAAAAAAAAAAAAAAbP/////UAAAAAAAAAAAAAAAAAAAAbP/////UAAAAAAAAAAAAAAAAAAAAbP////////////////9AAAAAAAAAbP////////////////9AAAAAAAAAbP////////////////9AAAAAAAAAbP////////////////9AAAAAAAAAbP/////UAAAAAAAAAAAAAAAAAAAAbP/////UAAAAAAAAAAAAAAAAAAAAbP/////UAAAAAAAAAAAAAAAAAAAAbP/////UAAAAAAAAAAAAAAAAAAAAbP//////////////////FAAAAAAAbP//////////////////FAAAAAAAbP//////////////////FAAAAAAAbP//////////////////FAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAA'], 'Í': [12, 'AAAAAAAAAAAAAAAAAAAAAAACxP//2hkAAAAAAAB0///dHAAAAAAAACn3/+EfAAAAAAAAA8r/5SMAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAbP/////UAAAAAAAAbP/////UAAAAAAAAbP/////UAAAAAAAAbP/////UAAAAAAAAbP/////UAAAAAAAAbP/////UAAAAAAAAbP/////UAAAAAAAAbP/////UAAAAAAAAbP/////UAAAAAAAAbP/////UAAAAAAAAbP/////UAAAAAAAAbP/////UAAAAAAAAbP/////UAAAAAAAAbP/////UAAAAAAAAbP/////UAAAAAAAAbP/////UAAAAAAAAbP/////UAAAAAAAAbP/////UAAAAAAAAbP/////UAAAAAAAAbP/////UAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAA'], 'Ó': [26, 'AAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAi9P//oQEAAAAAAAAAAAAAAAAAAAAAAAAAAsH//6cDAAAAAAAAAAAAAAAAAAAAAAAAAABx//+tBAAAAAAAAAAAAAAAAAAAAAAAAAAAJvb/swUAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAk2SzOb49OHChTkAAAAAAAAAAAAAAAAAAFTb/////////////8MzAAAAAAAAAAAAAAGS//////////////////hiAAAAAAAAAAAAhv////////////////////1PAAAAAAAAADz///////qOLwkOPKj///////ASAAAAAAAAvv/////9TAAAAAAAAHr//////4UAAAAAABj//////5cAAAAAAAAAAcf/////3wAAAAAAW///////MAAAAAAAAAAAYP//////IgAAAAB///////UCAAAAAAAAAAAo//////9FAAAAAJL/////3wAAAAAAAAAAABD//////1kAAAAAk//////fAAAAAAAAAAAAEf//////WQAAAAB///////QCAAAAAAAAAAAo//////9FAAAAAFv//////y8AAAAAAAAAAGD//////yIAAAAAGf//////lQAAAAAAAAAAxf/////fAAAAAAAAvv/////9SQAAAAAAAHf//////4UAAAAAAAA9///////6jC4IDTum///////xEgAAAAAAAACH/////////////////////U8AAAAAAAAAAAGT//////////////////hjAAAAAAAAAAAAAABV3P/////////////FNAAAAAAAAAAAAAAAAAACTpTN5/j148OHOQAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAA=='], 'Ú': [25, 'AAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAJ///+0uAAAAAAAAAAAAAAAAAAAAAAAAAEz//+8yAAAAAAAAAAAAAAAAAAAAAAAAABLm//I3AAAAAAAAAAAAAAAAAAAAAAAAAACm//Q7AAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAGz/////1AAAAAAAABj//////ywAAAAAAABs/////9QAAAAAAAAY//////8sAAAAAAAAbP/////UAAAAAAAAGP//////LAAAAAAAAGz/////1AAAAAAAABj//////ywAAAAAAABs/////9QAAAAAAAAY//////8sAAAAAAAAbP/////UAAAAAAAAGP//////LAAAAAAAAGz/////1AAAAAAAABj//////ywAAAAAAABs/////9QAAAAAAAAY//////8sAAAAAAAAbP/////UAAAAAAAAGP//////LAAAAAAAAGz/////1AAAAAAAABj//////ywAAAAAAABs/////9QAAAAAAAAY//////8sAAAAAAAAav/////VAAAAAAAAGf//////KgAAAAAAAFz/////4AAAAAAAACX//////xsAAAAAAABH//////wKAAAAAABL//////0IAAAAAAAAEv7/////YQAAAAAApv/////QAAAAAAAAAADF//////NkFQQijf//////hAAAAAAAAAAATv//////////////////9RcAAAAAAAAAAACX/////////////////lcAAAAAAAAAAAAAAnr4////////////6EsAAAAAAAAAAAAAAAAAFnWz4PP879ilXgcAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAA='], 'Ü': [25, 'AAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAA8P//SACI//+wAAAAAAAAAAAAAAAAAAAAAPD//0gAiP//sAAAAAAAAAAAAAAAAAAAAADw//9IAIj//7AAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAGz/////1AAAAAAAABj//////ywAAAAAAABs/////9QAAAAAAAAY//////8sAAAAAAAAbP/////UAAAAAAAAGP//////LAAAAAAAAGz/////1AAAAAAAABj//////ywAAAAAAABs/////9QAAAAAAAAY//////8sAAAAAAAAbP/////UAAAAAAAAGP//////LAAAAAAAAGz/////1AAAAAAAABj//////ywAAAAAAABs/////9QAAAAAAAAY//////8sAAAAAAAAbP/////UAAAAAAAAGP//////LAAAAAAAAGz/////1AAAAAAAABj//////ywAAAAAAABs/////9QAAAAAAAAY//////8sAAAAAAAAav/////VAAAAAAAAGf//////KgAAAAAAAFz/////4AAAAAAAACX//////xsAAAAAAABH//////wKAAAAAABL//////0IAAAAAAAAEv7/////YQAAAAAApv/////QAAAAAAAAAADF//////NkFQQijf//////hAAAAAAAAAAATv//////////////////9RcAAAAAAAAAAACX/////////////////lcAAAAAAAAAAAAAAnr4////////////6EsAAAAAAAAAAAAAAAAAFnWz4PP879ilXgcAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAA='], 'Ñ': [25, 'AAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAR9nqjw0AAPbvAAAAAAAAAAAAAAAAAAAAFPT////XM0j/0QAAAAAAAAAAAAAAAAAAAGH/sRSS/////3oAAAAAAAAAAAAAAAAAAACB/2UAAFXW75sHAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAGz//////7gAAAAAAAAg/////9wAAAAAAABs////////QwAAAAAAIP/////cAAAAAAAAbP///////8wBAAAAACD/////3AAAAAAAAGz/////////WAAAAAAg/////9wAAAAAAABs/////////9wFAAAAIP/////cAAAAAAAAbP//////////bQAAACD/////3AAAAAAAAGz/////3P///+oNAAAg/////9wAAAAAAABs/////5DG////ggAAIP/////cAAAAAAAAbP////+QPf////QYACD/////3AAAAAAAAGz/////kACy////lwAg/////9wAAAAAAABs/////5AAK/z///smIP/////cAAAAAAAAbP////+QAACd////rCD/////3AAAAAAAAGz/////kAAAHPb///9X/////9wAAAAAAABs/////5AAAACI////3P/////cAAAAAAAAbP////+QAAAAEO3/////////3AAAAAAAAGz/////kAAAAABz/////////9wAAAAAAABs/////5AAAAAAB+H////////cAAAAAAAAbP////+QAAAAAABe////////3AAAAAAAAGz/////kAAAAAAAAtH//////9wAAAAAAABs/////5AAAAAAAABJ///////cAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAA='], 'Ç': [23, 'AAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAACd3s9zu++/ToVkNAAAAAAAAAAAAACiz/v////////////ByAAAAAAAAAABd9f///////////////8QAAAAAAAAAV/7/////////////////xAAAAAAAACP4///////TYyIIDShkwf/EAAAAAAAAqP//////mwQAAAAAAAAAO5YAAAAAAA/7/////8MDAAAAAAAAAAAAAAAAAAAAVP//////RgAAAAAAAAAAAAAAAAAAAAB8//////gGAAAAAAAAAAAAAAAAAAAAAJH/////4QAAAAAAAAAAAAAAAAAAAAAAkv/////gAAAAAAAAAAAAAAAAAAAAAAB8//////gGAAAAAAAAAAAAAAAAAAAAAFX//////0YAAAAAAAAAAAAAAAAAAAAAEPv/////wgIAAAAAAAAAAAAAAAAAAAAAqf//////lwQAAAAAAAAAO5UAAAAAAAAk+f//////0WEhBwwnZMD/xAAAAAAAAABb/v/////////////////EAAAAAAAAAABh9v///////////////8QAAAAAAAAAAAAqt/7////////////xcwAAAAAAAAAAAAAAKXm13e/88NWlXA0AAAAAAAAAAAAAAAAAAAAAN/q+BgAAAAAAAAAAAAAAAAAAAAAAAAAAjf98AAAAAAAAAAAAAAAAAAAAAAAAABKq/88AAAAAAAAAAAAAAAAAAAAAWP//////qQAAAAAAAAAAAAAAAAAAAABV///85qQWAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAA=='], '-': [14, 'AAAAAAAAAAAAAAAAAAAAAHz//////////xwAAAAAfP//////////HAAAAAB8//////////8cAAAAAHz//////////xwAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAA=='], '_': [16, 'AAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAA//////////////////8AAP//////////////////AAD//////////////////wAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAA='], '/': [12, 'AAAAAAAAAAAAAAAAAAAAAAAAAAbx//0WAAAAAAAAAEn//8MAAAAAAAAAAJn//3IAAAAAAAAAAeb//yIAAAAAAAAAOf//0gAAAAAAAAAAif//gQAAAAAAAAAA2P//MQAAAAAAAAAo///gAAAAAAAAAAB5//+QAAAAAAAAAADJ//9AAAAAAAAAABn+/+wDAAAAAAAAAGn//58AAAAAAAAAALn//08AAAAAAAAADvn/9QkAAAAAAAAAWf//rgAAAAAAAAAAqf//XgAAAAAAAAAG8f/7EgAAAAAAAABJ//+9AAAAAAAAAACZ//9tAAAAAAAAAAHm//8dAAAAAAAAADn//8wAAAAAAAAAAIn//3wAAAAAAAAAANj//ywAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAA'], '.': [13, 'AAAAAAAAAAAAAAAAAAAAACT/////yAAAAAAAAAAk/////8gAAAAAAAAAJP/////IAAAAAAAAACT/////yAAAAAAAAAAk/////8gAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAA='], ':': [13, 'AAAAAAAAAAAAAAAAAAAAAADg/////xAAAAAAAAAA4P////8QAAAAAAAAAOD/////EAAAAAAAAADg/////xAAAAAAAAAA4P////8QAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAA4P////8QAAAAAAAAAOD/////EAAAAAAAAADg/////xAAAAAAAAAA4P////8QAAAAAAAAAOD/////EAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAA='], '+': [25, 'AAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAA5P//XAAAAAAAAAAAAAAAAAAAAAAAAAAAAOT//1wAAAAAAAAAAAAAAAAAAAAAAAAAAADk//9cAAAAAAAAAAAAAAAAAAAAAAAAAAAA5P//XAAAAAAAAAAAAAAAAAAAAAAAAAAAAOT//1wAAAAAAAAAAAAAAAAAAAAAAAAAAADk//9cAAAAAAAAAAAAAAAAAAAAAAAAAAAA5P//XAAAAAAAAAAAAAAAAAAI//////////////////////+AAAAAAAAACP//////////////////////gAAAAAAAAAj//////////////////////4AAAAAAAAAAAAAAAAAAAOT//1wAAAAAAAAAAAAAAAAAAAAAAAAAAADk//9cAAAAAAAAAAAAAAAAAAAAAAAAAAAA5P//XAAAAAAAAAAAAAAAAAAAAAAAAAAAAOT//1wAAAAAAAAAAAAAAAAAAAAAAAAAAADk//9cAAAAAAAAAAAAAAAAAAAAAAAAAAAA5P//XAAAAAAAAAAAAAAAAAAAAAAAAAAAAOT//1wAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAA='], '(': [15, 'AAAAAAAAAAAAAAAAAAAAAAAAAAAAAcn///9SAAAAAAAAAAAAX////9cCAAAAAAAAAAAG4f///18AAAAAAAAAAABn////6gQAAAAAAAAAAAHY////lQAAAAAAAAAAAED/////PAAAAAAAAAAAAJn////pAQAAAAAAAAAAANv///+xAAAAAAAAAAAAGf////96AAAAAAAAAAAAU/////9JAAAAAAAAAAAAbf////80AAAAAAAAAAAAg/////8hAAAAAAAAAAAAk/////8UAAAAAAAAAAAAg/////8iAAAAAAAAAAAAbv////80AAAAAAAAAAAAVP////9JAAAAAAAAAAAAG/////96AAAAAAAAAAAAANv///+vAAAAAAAAAAAAAJn////mAAAAAAAAAAAAAED/////OQAAAAAAAAAAAAHZ////kgAAAAAAAAAAAABn////6AQAAAAAAAAAAAAG4f///10AAAAAAAAAAAAAYP///9YBAAAAAAAAAAAAAcn///9SAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAA'], ')': [15, 'AAAAAAAAAAAAAAAAAAAAAAAAhP///5YAAAAAAAAAAAAAFPX///wtAAAAAAAAAAAAAJD///+yAAAAAAAAAAAAACD/////MgAAAAAAAAAAAADG////ogAAAAAAAAAAAABt////9w8AAAAAAAAAAAAa/////2IAAAAAAAAAAAAA4v///60AAAAAAAAAAAAAq////+wAAAAAAAAAAAAAev////8gAAAAAAAAAAAAZf////9CAAAAAAAAAAAAUv////9YAAAAAAAAAAAARP////9fAAAAAAAAAAAAU/////9OAAAAAAAAAAAAZf////85AAAAAAAAAAAAe/////8fAAAAAAAAAAAArf///+UAAAAAAAAAAAAA4////6YAAAAAAAAAAAAb/////2QAAAAAAAAAAABu////+RIAAAAAAAAAAADH////pQAAAAAAAAAAACH/////MwAAAAAAAAAAAJH///+zAAAAAAAAAAAAFPX///wuAAAAAAAAAAAAg////5YAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAA'], '←': [42, 'AAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAQMAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAADAAACAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAQQAA4pAAAMAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAADAAA3x/9CAAMAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAQQABID7//xBAAMAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAADAAA3yP//+v9BAAMAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAQQABID7//v+/f9BAAMAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAADAAA3yP///P///f9CAQQBAQEBAQEBAQEBAQEBAQEBAAAAAAAAAAAAAQQABID7//v+/////f8+AAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAADAAA3yP///P///////f9NERMRERERERERERERERERERARBAAAAAAAAQQABID7//v+///////////z7u/u7u7u7u7u7u7u7u7u7u3uPgADAAACAAA3yP///P//////////////////////////////////////QwADAAAAA4D7//v+///////////////+/v7+/v7+/v7+/v7+/v7+/vz+QgADAgNFy////P////////////////////////////////////////3/QgADAwRt+//7/v////////////////////////////////////////3/QgADAAEAJLj///z///////////////////////////////////////3/QgADAAADAABt8P/7/v/////////////9/f39/f39/f39/f39/f39/fv9QQADAAAAAgIAJrj///z/////////////////////////////////////RQADAAAAAAAEAABt8P/7/v///////v9yQURBQUFBQUFBQUFBQUFBQUFBEQABAAAAAAAAAgIAJrj///z//////f83AAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAEAABt8P/7/v///f9DAwYDAwMDAwMDAwMDAwMDAwMDAQAAAAAAAAAAAAAAAgIAJrj///z//f9BAAMAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAEAABt8P/7/P9BAAMAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAgIAJrj///xBAAMAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAEAABt7/8/AAMAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAgIAJcFIAAMAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAEAAEPAAEAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAgAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAEBAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAA'], '→': [42, 'AAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAgIAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAADAAADAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAQAXnBwAAwEAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAQAP/+hXAAAEAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAQAR6v//pxoAAwEAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAQAR7v77/+VYAAAEAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAQAR7v/++///pxoAAwEAAAAAAAAAAAAAAAABAQEBAQEBAQEBAQEBAQEBAgES7v/+//78/+VYAAAEAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAN7v/+////+///pxoAAwEAAAAAAAAAAAEQERAREREREREREREREREREREg7//+//////78/+VYAAAEAAAAAAAAAA/g7u7u7u7u7u7u7u7u7u7u7+7w/v//////////+///pxoAAwEAAAAAABD0//////////////////////////////////////78/+VYAAAEAAAAABDv/v3+/v7+/v7+/v7+/v7+/v7+////////////////+///pxkAAAAAABDw//7///////////////////////////////////////78/+VmCAIAABDw//7////////////////////////////////////////7//+aDQIBABDw//7//////////////////////////////////////f3/2UYAAAAAABDu/fz9/f39/f39/f39/f39/f39///////////////7//+SDwADAAAAABH7/////////////////////////////////////f3/2UcAAAMAAAAAAAQ+QUFBQUFBQUFBQUFBQUFBQkFO8v/+///////7//+SDwAEAQAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAE7f/+/////f3/2UcAAAMAAAAAAAAAAAADAwMDAwMDAwMDAwMDAwMDBAMU7v/+///7//+SDwAEAQAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAQAR7v/+/f3/2UcAAAMAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAQAR7v/6//+SDwAEAQAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAQAR6/7/2UcAAAMAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAQAP9/+RDwAEAQAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAQAWzksAAAMAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAJCQADAQAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAMAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAQAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAA'], '↑': [32, 'AAAAAAAAAAAAAAAAAAAAAgIAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAIAAAEBAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAFAHCgAAIBAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAABABl//+ZAAMBAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAQAZf/8+f+aAAMBAAAAAAAAAAAAAAAAAAAAAAAAAAAEAGX//P7/+v+aAAMBAAAAAAAAAAAAAAAAAAAAAAAABABl//z+////+/+aAAMBAAAAAAAAAAAAAAAAAAAAAAQAZf/8/v//////+/+aAAMBAAAAAAAAAAAAAAAAAAAEAGX//P7/////////+/+aAAMBAAAAAAAAAAAAAAAABABl//z+////////////+/+aAAMBAAAAAAAAAAAAAAQAZf/8/v//////////////+/+aAAMBAAAAAAAAAAAEAGX//P7/////////////////+v+aAAMBAAAAAAAAAgBj//r8/f39///////////9/f38+P+YAAABAAAAAAICcf////////////////////////////+lCgIBAAAAAANEQUBCQUJBTvL//v////7/ckFEQUFBP0sOAAEAAAAAAAAAAAAAAAAE7f/+/////f83AAAAAAAAAAAAAAAAAAAAAwMDAwMEAxTu//7////9/0MDBgMDAwMDAQAAAAAAAAAAAAAAAAEAEe7//v////3/QQADAAAAAAAAAAAAAAAAAAAAAAAAAQAR7v/+/////f9BAAMAAAAAAAAAAAAAAAAAAAAAAAABABHu//7////9/0EAAwAAAAAAAAAAAAAAAAAAAAAAAAEAEe7//v////3/QQADAAAAAAAAAAAAAAAAAAAAAAAAAQAR7v/+/////f9BAAMAAAAAAAAAAAAAAAAAAAAAAAABABHu//7////9/0EAAwAAAAAAAAAAAAAAAAAAAAAAAAEAEe7//v////3/QQADAAAAAAAAAAAAAAAAAAAAAAAAAQAR7v/+/////f9BAAMAAAAAAAAAAAAAAAAAAAAAAAABABHu//7////9/0EAAwAAAAAAAAAAAAAAAAAAAAAAAAEAEe7//v////3/QQADAAAAAAAAAAAAAAAAAAAAAAAAAQAR7v/+/////f9BAAMAAAAAAAAAAAAAAAAAAAAAAAABABHs/fz9/f37/UAAAwAAAAAAAAAAAAAAAAAAAAAAAAEAEvr/////////RAADAAAAAAAAAAAAAAAAAAAAAAAAAAAEPEBAQEBAQEAQAAEAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAA=='], '↓': [32, 'AAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAEPEBAQEBAQEAQAAAAAAAAAAAAAAAAAAAAAAAAAAAEAEODw7/Dw8O7wPQADAAAAAAAAAAAAAAAAAAAAAAAAAQAR8v////////9CAAMAAAAAAAAAAAAAAAAAAAAAAAABABHt/v3+/v78/kEAAwAAAAAAAAAAAAAAAAAAAAAAAAEAEe7//v////3/QQADAAAAAAAAAAAAAAAAAAAAAAAAAQAR7v/+/////f9BAAMAAAAAAAAAAAAAAAAAAAAAAAABABHu//7////9/0EAAwAAAAAAAAAAAAAAAAAAAAAAAAEAEe7//v////3/QQADAAAAAAAAAAAAAAAAAAAAAAAAAQAR7v/+/////f9BAAMAAAAAAAAAAAAAAAAAAAAAAAABABHu//7////9/0EAAwAAAAAAAAAAAAAAAAAAAAAAAAEAEe7//v////3/QQADAAAAAAAAAAAAAAAAAAAAAAAAAQAR7v/+/////f9BAAMAAAAAAAAAAAAAAAAAAAAAAAABABHu//7////9/0EAAwAAAAAAAAAAAAAAAAAAAAAAAAEAEe7//v////3/QQADAAAAAAAAAAAAAAAAAAEBAQEBAgES7v/+/////f9CAQQBAQEBAQAAAAAAAAAAAAAAAAAAAA3u//7////9/z4AAAAAAAAAAAAAAAAAAAIaDhARERERIO///v////3/TRETERARDhkIAAAAAAACA4n46u7v7+7w/v/////////z7u/u7+v2uRACAQAAAAECAZ7//////////////////////////84WAAEAAAAAAAECAJn/+f7+/v///////////v7++v/JEAACAAAAAAAAAAEDAJr/+/////////////////v/yhEAAgAAAAAAAAAAAAEDAJr/+//////////////7/8oRAAIAAAAAAAAAAAAAAAEDAJr/+///////////+//KEQACAAAAAAAAAAAAAAAAAAEDAJr/+/////////v/yhEAAgAAAAAAAAAAAAAAAAAAAAEDAJr/+//////7/8oRAAIAAAAAAAAAAAAAAAAAAAAAAAEDAJr/+///+//KEQACAAAAAAAAAAAAAAAAAAAAAAAAAAEDAJr/+/v/yhEAAgAAAAAAAAAAAAAAAAAAAAAAAAAAAAEDAJr//8oRAAIAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAEDAKPTEAACAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAEBAgwAAgAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAEAAAAAAAAAAAAAAAAAAA==']}

def sticker_label(text, index, auto):
    text = str(text).replace('\r\n','\n').replace('\r','\n').strip().upper()
    if not text or any(ch not in _STICKER_GLYPHS and ch != '\n' for ch in text):
        raise ValueError('Escribe letras, numeros, espacios, signos o flechas compatibles.')
    if not auto or '\n' in text: return text
    match = re.fullmatch(r'(.*?)(\d+)',text)
    if match:
        out = match[1]+str(int(match[2])+index).zfill(len(match[2]))
    else:
        out = text+str(index+1).zfill(2)
    return out

def sticker_render_text(text,left=0,right=0):
    raw=str(text).strip().upper()
    if raw:raw=sticker_label(raw,0,False)
    return sticker_label(' '.join(t for t in (_STICKER_ARROWS[left],raw,_STICKER_ARROWS[right]) if t),0,False)

def sticker_line_factor(text):
    return (32+40*(len(text.split("\n"))-1))/32.

def sticker_natural_width(text,height):
    # Match the raster's own glyph metrics and leave the same side margins.
    lines=text.split('\n')
    total=max(sum(_STICKER_GLYPHS[c][0]+2 for c in line)-2 for line in lines)
    return max(1.,height*max(.75,total*.67/((32+40*(len(lines)-1))*.86)))

def sticker_palette(color):
    rgb=tuple(bytes.fromhex(_STICKER_COLORS.get(color,'F5D342')))
    return rgb, (255,255,255) if color in ('Azul','Rojo') else (12,12,12)

def sticker_layout(text,w,h):
    lines=[[_STICKER_GLYPHS[c] for c in line] for line in text.split('\n')]
    widths=[max(0,sum(g[0]+2 for g in line)-2) for line in lines]
    tall=32+40*(len(lines)-1)
    scale=min(w*.86/max(1,max(widths)),h*.67/tall)
    return [(line,(w-total*scale)/2,(h-tall*scale)/2+i*40*scale,scale) for i,(line,total) in enumerate(zip(lines,widths))]

def sticker_raster_size(width,height):
    ratio=width/height
    if not (width>0 and height>0 and 1/_STICKER_MAX_RATIO-1e-10<=ratio<=_STICKER_MAX_RATIO+1e-10):
        raise ValueError('Proporcion de pegatina no valida.')
    r=max(ratio,1/ratio)
    long=max(512,min(4096,math.ceil(r*64)))
    short=max(16,round(long/r))
    return (long,short) if ratio>=1 else (short,long)

def sticker_png(text, color, width, height, pixels=None):
    # Generate RGBA PNG using the standard library only. Embedded raster glyphs
    # avoid external fonts, packages, installations, or downloaded resources.
    W,H=pixels if pixels is not None else sticker_raster_size(width,height)
    rgb,ink=sticker_palette(color)
    data=bytearray(W*H*4)
    radius=max(1,round(min(W,H)*.07)); border=max(1,round(min(W,H)*.055))
    def inside(x,y,inset):
        if x<inset or y<inset or x>=W-inset or y>=H-inset:return False
        r=max(1,radius-inset)
        dx=max(0,inset+r-x,x-(W-1-inset-r)); dy=max(0,inset+r-y,y-(H-1-inset-r))
        return dx*dx+dy*dy<=r*r
    edge=(12,12,12,255)
    for y in range(H):
        for x in range(W):
            if inside(x,y,0):
                k=(y*W+x)*4; data[k:k+4]=bytes((*rgb,255) if inside(x,y,border) else edge)
    for glyphs,start_x,start_y,scale in sticker_layout(text,W,H):
        cursor=0
        for gw,encoded in glyphs:
            bitmap=base64.b64decode(encoded)
            for yy in range(max(0,int(start_y)),min(H,math.ceil(start_y+32*scale))):
                gy=min(31,max(0,int((yy-start_y)/scale)))
                for xx in range(max(0,math.ceil(start_x+cursor*scale)),min(W,math.ceil(start_x+(cursor+gw)*scale))):
                    gx=min(gw-1,max(0,int((xx-start_x)/scale-cursor)))
                    a=bitmap[gy*gw+gx]
                    if a:
                        k=(yy*W+xx)*4
                        for j in range(3): data[k+j]=(ink[j]*a+data[k+j]*(255-a))//255
            cursor+=gw+2
    def chunk(tag,body):return struct.pack('>I',len(body))+tag+body+struct.pack('>I',zlib.crc32(tag+body)&0xffffffff)
    raw=b''.join(b'\0'+data[y*W*4:(y+1)*W*4] for y in range(H))
    return b'\x89PNG\r\n\x1a\n'+chunk(b'IHDR',struct.pack('>IIBBBBB',W,H,8,6,0,0,0))+chunk(b'IDAT',zlib.compress(raw,9))+chunk(b'IEND',b'')

def sticker_file(text,color,width,height):
    # Cache by raster aspect, not physical size: dragging does not regenerate PNGs.
    w,h=sticker_raster_size(width,height)
    return _st_cached_image(text,color,w,h)

@lru_cache(maxsize=128)
def _st_cached_image(text,color,w,h):
    blob=sticker_png(text,color,w,h,pixels=(w,h))
    folder=Path(tempfile.gettempdir())/'LDHconnect_pegatinas';folder.mkdir(parents=True,exist_ok=True)
    path=folder/(hashlib.sha256(blob).hexdigest()+'.png')
    if not path.exists():path.write_bytes(blob)
    return str(path)

def sticker_items(design):
    # One native decal per component; linked/derived decals are not editable.
    out=[]
    for comp in design.allComponents:
        for decal in comp.decals:
            if decal.name.startswith(_STICKER_PREFIX) and not decal.isDerived:
                out.append((comp,decal))
    return out

def sticker_name(text,color,width,height):
    return _STICKER_PREFIX+text+' | '+color+' | '+format(width,'.3f')+'x'+format(height,'.3f')+' | '+uuid.uuid4().hex[:8]

def sticker_project_pick(face, point):
    # The selection point is picked on a display mesh, which can differ from
    # the exact BRep plane. Project onto the real plane before trim checking.
    if point is None:return None
    if face.isPointOnFace(point):return point.copy()
    plane=adsk.core.Plane.cast(face.geometry)
    if not plane:return None
    p=_st_xyz(point);origin=_st_xyz(plane.origin);normal=_st_unit(_st_xyz(plane.normal))
    projected=_st_pt(_st_sub(p,_st_mul(normal,_st_dot(_st_sub(p,origin),normal))))
    if face.isPointOnFace(projected):return projected
    # Autodesk's bounded surface evaluator can snap a pick close to a trim.
    try:
        ev=face.evaluator;ok,uv=ev.getParameterAtPoint(projected)
        if ok and ev.isParameterOnFace(uv):
            ok,p=ev.getPointAtParameter(uv)
            if ok and face.isPointOnFace(p):return p
    except Exception:pass
    return None

def sticker_face(design, selection):
    face=adsk.fusion.BRepFace.cast(selection.entity)
    if not face or not adsk.core.Plane.cast(face.geometry) or not face.body.isSolid or not face.body.isVisible:
        raise ValueError('Selecciona una cara plana de un cuerpo solido visible.')
    raw=selection.point
    point=sticker_project_pick(face,raw)
    occ=face.assemblyContext
    if occ:
        comp=occ.component
        matches=[o for o in design.rootComponent.allOccurrences if o.component==comp]
        if len(matches)!=1:
            raise ValueError('Componente repetido: una calcomania nativa se copiaria a todas sus instancias. Usa un componente independiente.')
        if occ.isReferencedComponent: raise ValueError('Componente vinculado: edita una copia local.')
        inv=occ.transform2.copy()
        if not inv.invert():raise ValueError('No se pudo transformar la posicion de la cara.')
        native=face.nativeObject
        if not native:raise ValueError('No se pudo obtener la cara local.')
        if point is not None:
            point.transformBy(inv);point=sticker_project_pick(native,point)
        if point is None and raw is not None:
            # Some selection contexts return the point in native coordinates.
            # Prefer the transformed root pick, then try the native pick.
            p=raw.copy();p.transformBy(inv)
            point=sticker_project_pick(native,p) or sticker_project_pick(native,raw)
        face=native
    else:comp=face.body.parentComponent
    if point is None:
        # A selected face is unambiguous even if Fusion did not return a
        # usable click. Start from its guaranteed interior point; the user
        # can move the preview using the existing manipulators.
        point=face.pointOnFace.copy();fallback=True
    else:fallback=False
    if not face.isPointOnFace(point):raise ValueError('No se pudo verificar el punto local de la cara.')
    return comp,face,point,fallback

def _st_dot(a,b):return sum(x*y for x,y in zip(a,b))
def _st_sub(a,b):return tuple(x-y for x,y in zip(a,b))
def _st_add(a,b):return tuple(x+y for x,y in zip(a,b))
def _st_mul(a,k):return tuple(x*k for x in a)
def _st_cross(a,b):return (a[1]*b[2]-a[2]*b[1],a[2]*b[0]-a[0]*b[2],a[0]*b[1]-a[1]*b[0])
def _st_unit(a):
    n=math.sqrt(_st_dot(a,a))
    if n<1e-10:raise ValueError('Direccion de pegatina no valida.')
    return _st_mul(a,1/n)
def _st_xyz(p):return (p.x,p.y,p.z)
def _st_pt(v):return adsk.core.Point3D.create(*v)
def _st_vec(v):return adsk.core.Vector3D.create(*v)

# J97 experimental: track rigid face motion on the native Move/Copy command.
# No model edits, no component conversion, no timeline rollback or polling.
_sticker_follow_id='Roman_LDHconnectV2_StickerFollow_J97'
_sticker_follow_event=None
_sticker_follow_hooks=[]
_sticker_follow_snapshot=None
_sticker_follow_pending=None
_sticker_follow_busy=False


def sticker_rigid_frame(points):
    a,b,c=points[:3]
    x=_st_unit(_st_sub(b,a))
    z=_st_unit(_st_cross(x,_st_sub(c,a)))
    return a,x,_st_cross(z,x),z


def sticker_rigid_map(before,after,origin,vectors,tol=0.002):
    # Map an unchanged planar face through a rigid motion, not a resize.
    a,x,y,z=sticker_rigid_frame(before)
    b,u,v,w=sticker_rigid_frame(after)
    def rotate(d):
        return _st_add(_st_add(_st_mul(u,_st_dot(d,x)),_st_mul(v,_st_dot(d,y))),_st_mul(w,_st_dot(d,z)))
    def point(p):return _st_add(b,rotate(_st_sub(p,a)))
    def distance(p,q):
        d=_st_sub(p,q);return math.sqrt(_st_dot(d,d))
    if len(before)!=len(after) or any(distance(point(p),q)>tol for p,q in zip(before,after)):
        return None
    if all(distance(p,q)<1e-6 for p,q in zip(before,after)):return None
    return point(origin),tuple(rotate(d) for d in vectors)


def sticker_follow_capture(design):
    rows=[]
    for comp,decal in sticker_items(design):
        try:
            if not decal.isValid or decal.isChainFaces or len(decal.faces)!=1:continue
            face=decal.faces[0]
            if not face.isValid or not adsk.core.Plane.cast(face.geometry):continue
            pos,x,y,z=decal.transform.getAsCoordinateSystem()
            if not face.isPointOnFace(pos):continue
            verts=list(face.vertices)
            if len(verts)<3 or len(verts)>128:continue
            def xyz(v):return _st_xyz(v.geometry)
            def sq(v):return _st_dot(v,v)
            first=verts[0]; a=xyz(first)
            second=max(verts[1:],key=lambda v:sq(_st_sub(xyz(v),a)))
            d=_st_sub(xyz(second),a)
            candidates=[v for v in verts if v!=first and v!=second]
            third=max(candidates,key=lambda v:sq(_st_cross(d,_st_sub(xyz(v),a))))
            ordered=[first,second,third]+[v for v in verts if v not in (first,second,third)]
            points=[xyz(v) for v in ordered]
            sticker_rigid_frame(points) # reject collinear anchors
            rows.append((comp,decal,face.entityToken,face.body.entityToken,
                         [v.entityToken for v in ordered],points,_st_xyz(pos),tuple(_st_xyz(v) for v in (x,y,z))))
        except Exception:continue
    return rows


def sticker_follow_one(design,row):
    comp,old,face_token,body_token,vertex_tokens,before,origin,vectors=row
    if not old.isValid or not comp.isValid:return False
    def entity(token,cast):
        matches=[e for raw in design.findEntityByToken(token) if (e:=cast(raw)) and e.isValid]
        return matches[0] if len(matches)==1 else None
    face=entity(face_token,adsk.fusion.BRepFace.cast)
    body=entity(body_token,adsk.fusion.BRepBody.cast)
    if not face or not body or face.body!=body or body.parentComponent!=comp:return False
    if not adsk.core.Plane.cast(face.geometry) or len(list(face.vertices))!=len(before):return False
    vertices=list(face.vertices);after=[]
    for token in vertex_tokens:
        vertex=entity(token,adsk.fusion.BRepVertex.cast)
        if not vertex or vertex not in vertices:return False
        after.append(_st_xyz(vertex.geometry))
    result=sticker_rigid_map(before,after,origin,vectors)
    if result is None:return False
    point,axes=result
    p=_st_pt(point)
    if not face.isPointOnFace(p):return False
    ok,normal=face.evaluator.getNormalAtPoint(p)
    if not ok or _st_dot(_st_unit(_st_xyz(normal)),_st_unit(axes[2]))<.999:return False
    # If Fusion has already repositioned it, do not move it a second time.
    now=tuple(_st_xyz(v) for v in old.transform.getAsCoordinateSystem())
    desired=(point,)+axes
    def near(a,b):return all(_st_dot(_st_sub(x,y),_st_sub(x,y))<1e-10 for x,y in zip(a,b))
    if near(now,desired):return False
    # Refuse ambiguous partial/native moves or edits to the decal itself.
    if not near(now,(origin,)+vectors):return False
    matrix=adsk.core.Matrix3D.create()
    if not matrix.setWithCoordinateSystem(p,*[_st_vec(v) for v in axes]):return False
    # Recreate at the end of the current timeline rather than redefine an
    # earlier feature using post-move coordinates. Never delete until verified.
    name=old.name;opacity=old.opacity;visible=old.isLightBulbOn
    with tempfile.TemporaryDirectory(prefix='ldh_sticker_follow_') as folder:
        path=str(Path(folder)/'sticker.png')
        if not old.saveImage(path):return False
        inp=comp.decals.createInput(path,[face],p)
        if not inp:return False
        inp.isChainFaces=False;inp.opacity=opacity;inp.transform=matrix
        new=comp.decals.add(inp)
        if not new:return False
        try:
            if not new.isValid or not new.faces or new.faces[0]!=face:raise ValueError('Cara no verificada')
            if not near(tuple(_st_xyz(v) for v in new.transform.getAsCoordinateSystem()),desired):raise ValueError('Posicion no verificada')
            new.name=name;new.isLightBulbOn=visible
            if not old.deleteMe():raise ValueError('No se pudo sustituir la pegatina')
        except Exception:
            if new.isValid:new.deleteMe()
            raise
    return True


def sticker_follow_is_move(args):
    cid=str(args.commandId).lower()
    # Autodesk native Move/Copy command, never Remove or LDH's own commands.
    return 'move' in cid and 'remove' not in cid and 'ldh' not in cid


class StickerFollowStart(adsk.core.ApplicationCommandEventHandler):
    def __init__(self):super().__init__()
    def notify(self,args):
        global _sticker_follow_snapshot
        if _sticker_follow_busy or not sticker_follow_is_move(args):return
        _sticker_follow_snapshot=None
        try:
            app=adsk.core.Application.get();design=adsk.fusion.Design.cast(app.activeProduct)
            if design and app.activeDocument:
                rows=sticker_follow_capture(design)
                if rows:_sticker_follow_snapshot=(app.activeDocument,design,args.commandId,rows)
        except Exception as exc:adsk.core.Application.get().log('LDH PEGATINAS movimiento inicial: '+str(exc))


class StickerFollowEnd(adsk.core.ApplicationCommandEventHandler):
    def __init__(self):super().__init__()
    def notify(self,args):
        global _sticker_follow_snapshot,_sticker_follow_pending
        snap=_sticker_follow_snapshot
        if _sticker_follow_busy or not snap or args.commandId!=snap[2]:return
        try:
            completed=adsk.core.CommandTerminationReason.CompletedTerminationReason
            if args.terminationReason!=completed:
                # A preemption can occur before the command UI opens.
                if args.terminationReason==adsk.core.CommandTerminationReason.CancelledTerminationReason:_sticker_follow_snapshot=None
                return
            _sticker_follow_snapshot=None
            _sticker_follow_pending=(snap,0)
            if not adsk.core.Application.get().fireCustomEvent(_sticker_follow_id):_sticker_follow_pending=None
        except Exception as exc:adsk.core.Application.get().log('LDH PEGATINAS movimiento final: '+str(exc))


class StickerFollowApply(adsk.core.CustomEventHandler):
    def __init__(self):super().__init__()
    def notify(self,args):
        global _sticker_follow_pending,_sticker_follow_busy
        queued=_sticker_follow_pending;_sticker_follow_pending=None
        if not queued or _sticker_follow_busy:return
        (doc,design,cid,rows),attempt=queued
        app=adsk.core.Application.get()
        try:
            if app.activeDocument!=doc or not design.isValid:return
            if app.userInterface.activeCommand not in ('','SelectCommand'):
                if attempt<2:
                    _sticker_follow_pending=((doc,design,cid,rows),attempt+1)
                    if not app.fireCustomEvent(_sticker_follow_id):_sticker_follow_pending=None
                return
            _sticker_follow_busy=True;count=0
            for row in rows:
                try:count+=int(sticker_follow_one(design,row))
                except Exception as exc:app.log('LDH PEGATINAS seguimiento omitido: '+str(exc))
            if count:app.activeViewport.refresh()
        except Exception as exc:app.log('LDH PEGATINAS seguimiento: '+str(exc))
        finally:_sticker_follow_busy=False


def sticker_follow_stop():
    global _sticker_follow_event,_sticker_follow_snapshot,_sticker_follow_pending,_sticker_follow_busy
    for event,handler in _sticker_follow_hooks:
        try:event.remove(handler)
        except Exception:pass
    _sticker_follow_hooks.clear()
    if _sticker_follow_event is not None:
        try:adsk.core.Application.get().unregisterCustomEvent(_sticker_follow_id)
        except Exception:pass
    _sticker_follow_event=None;_sticker_follow_snapshot=None;_sticker_follow_pending=None;_sticker_follow_busy=False


def sticker_follow_start(app):
    global _sticker_follow_event
    sticker_follow_stop()
    try:
        _sticker_follow_event=app.registerCustomEvent(_sticker_follow_id)
        for event,handler in ((app.userInterface.commandStarting,StickerFollowStart()),
                              (app.userInterface.commandTerminated,StickerFollowEnd()),
                              (_sticker_follow_event,StickerFollowApply())):
            if not event.add(handler):raise ValueError('No se pudo registrar el evento')
            _sticker_follow_hooks.append((event,handler))
    except Exception:
        sticker_follow_stop();raise


def sticker_axes(face,point):
    ok,n=face.evaluator.getNormalAtPoint(point)
    if not ok:raise ValueError('No se pudo obtener la normal de la cara.')
    normal=_st_unit(_st_xyz(n)); candidates=[];segments=[]
    for loop in face.loops:
        for edge in loop.edges:
            straight=adsk.core.Line3D.cast(edge.geometry) is not None
            if straight and edge.startVertex and edge.endVertex:
                pts=[_st_xyz(edge.startVertex.geometry),_st_xyz(edge.endVertex.geometry)]
                delta=_st_sub(pts[1],pts[0]);delta=_st_sub(delta,_st_mul(normal,_st_dot(delta,normal)))
                if loop.isOuter and _st_dot(delta,delta)>1e-12:candidates.append(delta)
            else:
                ev=edge.evaluator;ok,lo,hi=ev.getParameterExtents()
                if not ok:raise ValueError('No se pudo comprobar el borde de esta cara.')
                ok,points=ev.getStrokes(lo,hi,.005)
                if not ok or len(points)<2:raise ValueError('No se pudo comprobar el borde de esta cara.')
                pts=[_st_xyz(p) for p in points]
            segments.extend(zip(pts,pts[1:]))
    if not segments:raise ValueError('Cara sin contorno verificable.')
    if candidates:
        x=_st_unit(max(candidates,key=lambda v:_st_dot(v,v)))
    else:
        up=(0,0,1) if abs(normal[2])<.98 else (0,1,0)
        x=_st_unit(_st_cross(up,normal))
    # Stable readable orientation: long vertical profiles read bottom to top;
    # horizontal profiles use a deterministic positive model direction.
    dominant=max(range(3),key=lambda j:abs(x[j]))
    if x[dominant]<0:x=_st_mul(x,-1)
    y=_st_unit(_st_cross(normal,x))
    return x,y,normal,segments

def sticker_readable_axes(axes, screen_up, screen_right):
    # Resolve only the 180-degree ambiguity. Keep the long axis, dimensions,
    # contour and outward normal unchanged; never mirror the lettering.
    x,y,n,segments=axes
    up=_st_dot(y,screen_up)
    right=_st_dot(x,screen_right)
    # At nearly vertical screen angles the top axis may be horizontal.
    # Use the reading direction as a stable tie-break, not the model sign.
    flip=up < -1e-6 or (abs(up)<=1e-6 and right < -1e-6)
    if flip:return _st_mul(x,-1),_st_mul(y,-1),n,segments
    return axes

def sticker_view_axes(app,axes,local_to_root=None):
    # Fusion's camera is expressed in root coordinates; the decal/face is
    # native to its component. Bring the camera basis into that same frame.
    # A missing camera must not prevent placement or invalidate a saved decal.
    try:
        cam=app.activeViewport.camera
        forward=_st_unit(_st_sub(_st_xyz(cam.target),_st_xyz(cam.eye)))
        up=_st_unit(_st_xyz(cam.upVector))
        right=_st_unit(_st_cross(forward,up))
        up=_st_unit(_st_cross(right,forward))
        if local_to_root is not None:
            inv=local_to_root.copy()
            if not inv.invert():return axes
            a,b=_st_vec(up),_st_vec(right)
            if not a.transformBy(inv) or not b.transformBy(inv):return axes
            up,right=_st_unit(_st_xyz(a)),_st_unit(_st_xyz(b))
        return sticker_readable_axes(axes,up,right)
    except Exception:
        return axes

def _st_rot_axes(x,y,angle):
    c=math.cos(angle);q=math.sin(angle)
    return _st_add(_st_mul(x,c),_st_mul(y,q)),_st_add(_st_mul(x,-q),_st_mul(y,c))

def _st_segment_box(a,b,hx,hy):
    # Liang-Barsky clipping, including a hole entirely within the sticker.
    t0,t1=0.,1.
    for v,d,h in ((a[0],b[0]-a[0],hx),(a[1],b[1]-a[1],hy)):
        if abs(d)<1e-12:
            if abs(v)>h:return False
        else:
            l,r=sorted(((-h-v)/d,(h-v)/d));t0=max(t0,l);t1=min(t1,r)
            if t0>t1:return False
    return True

def sticker_face_bounds(anchor,axes):
    x,y,n,segments=axes;base=_st_xyz(anchor)
    coords=[(_st_dot(_st_sub(p,base),x),_st_dot(_st_sub(p,base),y)) for seg in segments for p in seg]
    return min(p[0] for p in coords),max(p[0] for p in coords),min(p[1] for p in coords),max(p[1] for p in coords)

def sticker_face_height(anchor,axes,dx=0.,dy=0.):
    # Local transverse section, not the global projected bounding box.
    # Mitres, tapered faces and holes can leave much less usable material
    # than the overall height. Pair intersections by even/odd parity.
    x,y,_,segments=axes;base=_st_xyz(anchor)
    loU,hiU,loV,hiV=sticker_face_bounds(anchor,axes)
    eps=min(.00001,(hiU-loU)*.00001)
    station=min(max(dx,loU+eps),hiU-eps)
    cuts=[]
    for p,q in segments:
        a,b=_st_sub(p,base),_st_sub(q,base)
        ax,ay=_st_dot(a,x),_st_dot(a,y);bx,by=_st_dot(b,x),_st_dot(b,y)
        if (ax<=station<bx) or (bx<=station<ax):
            cuts.append(ay+(by-ay)*(station-ax)/(bx-ax))
    cuts.sort()
    intervals=[(a,b) for a,b in zip(cuts[::2],cuts[1::2]) if b-a>1e-8]
    if len(cuts)%2==0 and intervals:
        # Prefer the actual material under the pick (or nearest interval
        # if a direct movement approaches the trim). Final fit checks BRep.
        a,b=min(intervals,key=lambda ab:(max(ab[0]-dy,dy-ab[1],0.),-(ab[1]-ab[0])))
        return min(hiV-loV,b-a)*10.
    return (hiV-loV)*10.

def sticker_fit(face,anchor,axes,width,height,angle,dx=0.,dy=0.):
    # Width and height in mm. Offsets in cm. Fit uniformly, never stretch text.
    x,y,n,segments=axes;u,v=_st_rot_axes(x,y,angle);base=_st_xyz(anchor)
    wanted=_st_add(base,_st_add(_st_mul(x,dx),_st_mul(y,dy)))
    # Clamp in the face's long/short axes, not the rotated sticker axes.
    # This keeps a rotated rectangle inside a narrow profile even at an edge.
    loU,hiU,loV,hiV=sticker_face_bounds(anchor,axes)
    spanU,spanV=hiU-loU,hiV-loV
    # Full face width is intentional. Permit touching the face boundary,
    # but never crossing it. Only numerical validation is inset (0.001 mm).
    margin=0.
    hw,hh=width/20.,height/20.
    c,q=abs(math.cos(angle)),abs(math.sin(angle))
    marginU=margin*(c+q);marginV=marginU
    extU,extV=hw*c+hh*q,hw*q+hh*c
    limit=min(1.,(spanU-2*marginU)/(2*extU),(spanV-2*marginV)/(2*extV))
    if limit<=0:raise ValueError('Cara demasiado estrecha para una pegatina.')
    cu,cv=_st_dot(_st_sub(wanted,base),x),_st_dot(_st_sub(wanted,base),y)
    def candidate(scale):
        a,b=hw*scale+margin,hh*scale+margin
        ex,ey=extU*scale+marginU,extV*scale+marginV
        eps=min(.0001,a*.01,b*.01)
        pu=min(max(cu,loU+ex),hiU-ex);pv=min(max(cv,loV+ey),hiV-ey)
        center=_st_add(base,_st_add(_st_mul(x,pu),_st_mul(y,pv)))
        if not face.isPointOnFace(_st_pt(center)):return None
        def xy(p):
            d=_st_sub(p,center);return _st_dot(d,u),_st_dot(d,v)
        for p,q in segments:
            if _st_segment_box(xy(p),xy(q),a-eps,b-eps):return None
        for i,j in ((-1,-1),(-1,1),(1,-1),(1,1)):
            corner=_st_add(center,_st_add(_st_mul(u,i*(a-eps)),_st_mul(v,j*(b-eps))))
            if not face.isPointOnFace(_st_pt(corner)):return None
        return center
    scale=limit;center=candidate(scale)
    if center is None:
        # Find a feasible size, then recover the largest tested size near
        # that interval instead of losing 15% at every coarse reduction.
        failed=scale
        for _ in range(34):
            scale*=.85;center=candidate(scale)
            if center is not None:break
            failed=scale
        if center is not None:
            for _ in range(10):
                mid=(scale+failed)/2.;trial=candidate(mid)
                if trial is None:failed=mid
                else:scale,center=mid,trial
    if center is None or min(width,height)*scale<1:
        raise ValueError('No cabe una pegatina aqui. Pulsa mas cerca del centro de la cara.')
    return _st_pt(center),u,v,n,width*scale,height*scale

def sticker_matrix(fit):
    point,x,y,n,w,h=fit
    matrix=adsk.core.Matrix3D.create()
    if not matrix.setWithCoordinateSystem(point,_st_vec(_st_mul(x,w/10)),_st_vec(_st_mul(y,h/10)),_st_vec(n)):
        raise ValueError('No se pudo orientar la pegatina.')
    return matrix

def sticker_create_fit(comp,face,fit,text,requested=None):
    point,x,y,n,width,height=fit
    # Raster ratio is that of the final fitted decal, so lettering scales with it.
    color=requested[5] if requested and len(requested)>5 else 'Amarillo'
    path=sticker_file(text,color,width,height)
    inp=comp.decals.createInput(path,[face],point)
    if not inp:raise ValueError('Fusion no pudo crear la calcomania.')
    inp.isChainFaces=False;inp.opacity=1.0;inp.transform=sticker_matrix(fit)
    decal=comp.decals.add(inp)
    if not decal:raise ValueError('Fusion no pudo pegar la calcomania.')
    try:
        # A committed sticker must remain a native decal of its host face,
        # never a world-space custom graphic. Let Fusion track that face
        # through body moves and occurrence transforms.
        attached=decal.faces
        if not attached or not any(f.isValid and f==face for f in attached):
            raise ValueError('Fusion no ha vinculado la pegatina a la cara seleccionada.')
        name=sticker_name(text.replace('\n','\\n'),color,width,height)
        if requested:
            name+=' | objetivo='+format(requested[0],'.6g')+'x'+format(requested[1],'.6g')
            if len(requested)>2:
                left,right,auto_length=requested[2:5]
                name+=' | flechas='+str(left)+','+str(right)+' | largoauto='+str(int(auto_length))
        decal.name=name
    except Exception:
        decal.deleteMe();raise
    return decal

def sticker_create(design,selection,text,color,width,height,angle):
    comp,face,point,_=sticker_face(design,selection)
    axes=sticker_axes(face,point)
    transform=None
    if comp!=design.rootComponent:
        matches=[o for o in design.rootComponent.allOccurrences if o.component==comp]
        if len(matches)==1:transform=matches[0].transform2
    axes=sticker_view_axes(adsk.core.Application.get(),axes,transform)
    return sticker_create_fit(comp,face,sticker_fit(face,point,axes,width,height,math.radians(angle)),text)

def sticker_export_manifest(design, filename):
    # Diagnostic transport for the next ESKALA integration, not an FBX export.
    # Keep matrices and images from the real decal API, not stale click positions.
    rows=[]
    with tempfile.TemporaryDirectory(prefix='ldh_decal_') as folder:
        contexts=[(design.rootComponent,None)]+[(o.component,o) for o in design.rootComponent.allOccurrences if o.isVisible]
        for comp,occ in contexts:
            for decal in comp.decals:
                if not decal.name.startswith(_STICKER_PREFIX) or not decal.isLightBulbOn:continue
                if not decal.isVisible:continue
                if not decal.faces or not all(f.body.isVisible for f in decal.faces):continue
                path=os.path.join(folder,uuid.uuid4().hex+'.png')
                if not decal.saveImage(path):raise ValueError('No se pudo recuperar '+decal.name)
                matrix=decal.transform.copy()
                if occ and not matrix.transformBy(occ.transform2):raise ValueError('No se pudo exportar la posicion de '+decal.name)
                rows.append({'name':decal.name,'occurrence':occ.fullPathName if occ else '', 'matrixCmRowMajor':list(matrix.asArray()),'imagePngBase64':base64.b64encode(Path(path).read_bytes()).decode('ascii'),'opacity':decal.opacity})
    payload={'format':'LDH_ESKALA_DECALS_V1','addon':VERSION,'coordinates':'Fusion root Z-up, centimetres, native decal transform; scale calibration pending','decals':rows}
    Path(filename).write_text(json.dumps(payload,ensure_ascii=False,indent=2),encoding='utf-8')
    return len(rows)

def sticker_requested_dimensions(width, height):
    w=float(str(width).replace(',','.')); raw=str(height).strip()
    h=40. if not raw or raw.lower()=='auto' else float(raw.replace(',','.'))
    if not (math.isfinite(w) and w>=1 and math.isfinite(h) and 1<=h<=1000):
        raise ValueError('Largo minimo: 1 mm. Alto objetivo: 1-1000 mm.')
    return w,h

def sticker_effective_dimensions(width, height, face_height=None):
    # The requested height is a ceiling, not the last fitted height. It is
    # restored when a sticker moves from a narrow face to a wider one.
    w,h=sticker_requested_dimensions(width,height)
    if face_height is not None:
        if not math.isfinite(face_height) or face_height<1:raise ValueError('Cara demasiado estrecha para una pegatina de 1 mm.')
        h=min(h,face_height)
    # Raster ratio guard: do not enlarge either requested dimension.
    w=min(w,h*_STICKER_MAX_RATIO);h=min(h,w*_STICKER_MAX_RATIO)
    return w,h

def sticker_scaled_dimensions(length_mm, ratio):
    if not math.isfinite(length_mm) or not math.isfinite(ratio) or ratio<=0:
        raise ValueError('Escala de pegatina no valida.')
    ratio=min(_STICKER_MAX_RATIO,max(1./_STICKER_MAX_RATIO,ratio))
    length_mm=min(256000.,1000./ratio,max(1.,1./ratio,length_mm))
    return length_mm,length_mm*ratio

@lru_cache(maxsize=64)
def sticker_preview_rects(text,ratio):
    # Normalized rectangles, same glyph shapes and proportions as the PNG.
    # Geometry is cached by text and aspect ratio, not cursor position.
    w,h=ratio,1.
    rects=[]
    for glyphs,start_x,start_y,scale in sticker_layout(text,w,h):
        x0=start_x-w/2;y0=h/2-start_y;cursor=0
        for gw,encoded in glyphs:
            bitmap=base64.b64decode(encoded)
            for yy in range(32):
                xx=0
                while xx<gw:
                    if bitmap[yy*gw+xx]<128:xx+=1;continue
                    start=xx
                    while xx<gw and bitmap[yy*gw+xx]>=128:xx+=1
                    rects.append(((x0+(cursor+start)*scale)/w,y0-(yy+1)*scale,(x0+(cursor+xx)*scale)/w,y0-yy*scale))
            cursor+=gw+2
    return tuple(rects)

def sticker_graphic_row(group,row,matrix=None):
    # A non-selectable temporary overlay. No native decal, BRep or material
    # is created while hovering. Slight offsets only avoid coplanar flicker.
    _,_,fit,text,requested=row
    rgb,ink=sticker_palette(requested[5] if len(requested)>5 else 'Amarillo')
    point,u,v,n,w,h=fit
    center=_st_xyz(point)
    if matrix:
        p=point.copy();p.transformBy(matrix);center=_st_xyz(p)
        dirs=[]
        for axis in (u,v,n):
            vec=_st_vec(axis);vec.transformBy(matrix);dirs.append(_st_unit(_st_xyz(vec)))
        u,v,n=dirs
    def mesh(rects,rgb,lift):
        coords=[];indices=[]
        for x0,y0,x1,y1 in rects:
            index=len(coords)//3
            for x,y in ((x0,y0),(x1,y0),(x1,y1),(x0,y1)):
                coords.extend(_st_add(center,_st_add(_st_mul(n,lift),_st_add(_st_mul(u,x*w/10),_st_mul(v,y*h/10)))))
            indices.extend(index+k for k in (0,1,2,0,2,3,2,1,0,3,2,0))
        if not coords:return
        g=group.addMesh(adsk.fusion.CustomGraphicsCoordinates.create(coords),indices,[],[])
        if g is None:raise ValueError('Fusion no pudo dibujar la vista previa grafica.')
        g.isSelectable=False
        g.color=adsk.fusion.CustomGraphicsSolidColorEffect.create(adsk.core.Color.create(*rgb,255))
    border=.055*min(w,h)
    mesh(((-.5,-.5,.5,.5),),(12,12,12),.010)
    mesh(((-.5+border/w,-.5+border/h,.5-border/w,.5-border/h),),rgb,.012)
    mesh(sticker_preview_rects(text,round(w/h,6)),ink,.014)

class StickerSession:
    def __init__(self,command,app):
        self.app=app;self.command=command;self.design=adsk.fusion.Design.cast(app.activeProduct)
        if not self.design:raise ValueError('Abre un diseno 3D.')
        if not hasattr(self.design.rootComponent,'decals'):raise ValueError('Actualiza Fusion: API de calcomanias requerida.')
        self.items=sticker_items(self.design);self.initial_visibility={d.name:d.isLightBulbOn for _,d in self.items};self.pending=[];self.context=None;self.busy=False;self.following=True;self.hover_row=None;self.hover_time=0.;self.hover_context=None;self.closed=False;self.doc=app.activeDocument;self.hover_graphics=None;self.fixed_graphics=None;self.graphics_error=None;self.last_hover_context=None;self.clicked_pick=None;self.accepted_pick=None;self.resume=None
        i=command.commandInputs;command.okButtonText='Aplicar y continuar' if _sticker_continue_event is not None else 'Aplicar';command.cancelButtonText='Cerrar';command.isExecutedWhenPreEmpted=False
        command.setDialogInitialSize(390,640)
        self.mode=i.addDropDownCommandInput('sticker_mode','Accion',adsk.core.DropDownStyles.TextListDropDownStyle)
        for k in ('Colocar','Editar pegatina','Ocultar / mostrar','Eliminar','Exportar prueba ESKALA'):self.mode.listItems.add(k,k=='Colocar','')
        self.target=i.addDropDownCommandInput('sticker_target','Pegatina',adsk.core.DropDownStyles.TextListDropDownStyle)
        self.target.listItems.add('Seleccionar...',True,'')
        for comp,d in self.items:self.target.listItems.add(comp.name+' / '+d.name[len(_STICKER_PREFIX):],False,'')
        self.kind=i.addDropDownCommandInput('sticker_kind','Tipo',adsk.core.DropDownStyles.TextListDropDownStyle)
        for label,color in (('Etiqueta','Amarillo'),('Instruccion','Azul'),('Advertencia','Rojo')):
            self.kind.listItems.add(label,color==_STICKER_DEFAULTS['color'],'')
        self.text=i.addTextBoxCommandInput('sticker_text','Texto',_STICKER_DEFAULTS['text'],4,False)
        self.left=i.addDropDownCommandInput('sticker_left','Flecha izquierda',adsk.core.DropDownStyles.TextListDropDownStyle)
        self.right=i.addDropDownCommandInput('sticker_right','Flecha derecha',adsk.core.DropDownStyles.TextListDropDownStyle)
        for control,key in ((self.left,'left'),(self.right,'right')):
            for index,label in enumerate(('Sin flecha','\u2190 Izquierda','\u2192 Derecha','\u2191 Arriba','\u2193 Abajo')):
                control.listItems.add(label,index==_STICKER_DEFAULTS[key],'')
        self.auto_length=i.addBoolValueInput('sticker_auto_length','Largo automatico',True,'',_STICKER_DEFAULTS['auto_length'])
        self.width=i.addStringValueInput('sticker_width','Largo manual (mm)',str(_STICKER_DEFAULTS['width']))
        self.height=i.addStringValueInput('sticker_height','Alto base por renglon (mm)',str(_STICKER_DEFAULTS['height']))
        self.auto=i.addBoolValueInput('sticker_auto','Numeracion auto.',True,'',_STICKER_DEFAULTS['auto'])
        self.faces=i.addSelectionInput('sticker_faces','Punto de pegado','Pulsa una cara plana en el punto deseado.')
        self.faces.addSelectionFilter('PlanarFaces');self.faces.setSelectionLimits(0,1);self.faces.isUseCurrentSelections=False
        self.move_x=i.addDistanceValueCommandInput('sticker_dx','Mover a lo largo',adsk.core.ValueInput.createByReal(0))
        self.move_y=i.addDistanceValueCommandInput('sticker_dy','Mover a lo ancho',adsk.core.ValueInput.createByReal(0))
        self.scale=i.addDistanceValueCommandInput('sticker_scale','Escala proporcional',adsk.core.ValueInput.createByReal(6))
        self.scale_ratio=40./60.
        self.angle=i.addAngleValueCommandInput('sticker_angle','Girar',adsk.core.ValueInput.createByReal(0))
        self.move_x.hasMinimumValue=False;self.move_y.hasMinimumValue=False
        self.scale.minimumValue=.1;self.scale.maximumValue=25600.
        self.handles=(self.move_x,self.move_y,self.scale,self.angle)
        for h in self.handles:h.isVisible=False
        self.follow=i.addBoolValueInput('sticker_follow','Mover / detener',False,'',False)
        self.series=i.addBoolValueInput('sticker_series','Serie: fijar con cada clic',True,'',False)
        self.add=i.addBoolValueInput('sticker_add','Fijar y colocar otra',False,'',False)
        self.undo=i.addBoolValueInput('sticker_undo','Quitar ultima pendiente',False,'',False)
        self.help=i.addTextBoxCommandInput('sticker_help','','',7,True)
        self.image=i.addImageCommandInput('sticker_image','Vista previa',sticker_file('T01','Amarillo',60,40))
        self.image.scaleFactor=.36;self.image.isFullWidth=True
        self.refresh()
        self.faces.hasFocus=True
    def action(self):return self.mode.selectedItem.index
    def existing(self):
        idx=self.target.selectedItem.index-1
        return self.items[idx] if 0<=idx<len(self.items) else None
    def color(self):return ('Amarillo','Azul','Rojo')[self.kind.selectedItem.index]
    def rendered(self):
        return sticker_render_text(self.text.text,self.left.selectedItem.index,self.right.selectedItem.index)
    def requested(self):
        base=float(str(self.height.value).replace(',','.'))
        if not math.isfinite(base) or base<=0:raise ValueError('Alto base positivo requerido.')
        w,h=sticker_requested_dimensions('1' if self.auto_length.value else self.width.value,min(1000.,base*sticker_line_factor(self.rendered())))
        if self.auto_length.value:w=sticker_natural_width(self.rendered(),h)
        return w,h,self.left.selectedItem.index,self.right.selectedItem.index,bool(self.auto_length.value),self.color()
    def values(self,context=None,dx=0.,dy=0.):
        w,h,*_=self.requested();ctx=context if context is not None else self.context
        face_h=sticker_face_height(ctx[2],ctx[3],dx,dy) if ctx else None
        if self.auto_length.value and face_h is not None:
            w*=min(1.,face_h/h)
        w,h=sticker_effective_dimensions(w,h,face_h)
        return self.rendered(),w,h
    def root_context(self,comp):
        if comp==self.design.rootComponent:return None
        matches=[o for o in self.design.rootComponent.allOccurrences if o.component==comp]
        if len(matches)!=1:raise ValueError('Componente repetido: utiliza un componente independiente.')
        return matches[0].transform2
    def configure(self,comp,face,point,angle=0.,axes=None):
        self.pick_fallback=False
        axes=axes or sticker_view_axes(self.app,sticker_axes(face,point),self.root_context(comp));self.context=(comp,face,point,axes)
        x,y,n,_=axes;world=point.copy();vx,vy=_st_vec(x),_st_vec(y);m=self.root_context(comp)
        if m:world.transformBy(m);vx.transformBy(m);vy.transformBy(m)
        self.move_x.value=0;self.move_y.value=0;self.angle.value=angle
        # Follow the selected point across the face. The fit clamps only
        # where needed to prevent the sticker from crossing the real border.
        self.move_x.setManipulator(world,vx);self.move_y.setManipulator(world,vy);self.angle.setManipulator(world,vx,vy)
        self.sync_scale_handle()
    def sync_scale_handle(self):
        # Put the arrow at the real rectangle edge. Its value is the fitted
        # length, even when the target length was clipped by a small face.
        # Do not call this while the scale arrow itself is being dragged.
        if not self.context:return
        row=self.current()
        if not row:return
        point,u,v,n,w,h=row[2]
        self.scale_ratio=h/w
        origin=_st_pt(_st_sub(_st_sub(_st_xyz(point),_st_mul(u,w/20.)),_st_mul(v,h/20.+.3)))
        direction=_st_vec(u);m=self.root_context(row[0])
        if m:origin.transformBy(m);direction.transformBy(m)
        self.scale.value=w/10.
        if not self.scale.setManipulator(origin,direction):
            raise ValueError('Fusion no pudo mostrar el control de escala.')
    def remember_click(self,args):
        # The native select event is the authoritative click, not preSelectEnd.
        # Save coordinates even if Fusion clears the selection before inputChanged.
        if self.busy or self.closed or self.action() not in (0,1):return
        if not args.activeInput or args.activeInput.id!=self.faces.id:return
        selection=args.selection
        if not selection:return
        if self.action()==1 and adsk.fusion.Decal.cast(selection.entity):return
        comp,face,point,fallback=sticker_face(self.design,selection)
        self.clicked_pick=(comp,face,point.copy(),fallback,time.monotonic())
    def accept_pick(self,comp,face,point,fallback,stamp=None):
        now=time.monotonic()
        cached=self.hover_context or self.last_hover_context
        if fallback and cached and cached[0]==comp and cached[1]==face:
            point=cached[2].copy();fallback=False
        # Native select and inputChanged can both report a single click.
        # Do not place two numbered stickers at that exact point.
        old=self.accepted_pick
        if old and old[0]==comp and old[1]==face and now-old[3]<.35 and _st_dot(_st_sub(_st_xyz(point),_st_xyz(old[2])),_st_sub(_st_xyz(point),_st_xyz(old[2])))<1e-10:
            return False
        angle=self.angle.value if self.context else 0.
        # Freeze the last displayed orientation on click; otherwise use
        # the camera at the moment of selection.
        axes=cached[3] if cached and cached[0]==comp and cached[1]==face else sticker_view_axes(self.app,sticker_axes(face,point),self.root_context(comp))
        self.configure(comp,face,point,angle,axes)
        self.following=False;self.pick_fallback=fallback
        # Save the logical placement before any graphic rebuild or selection clear.
        self.accepted_pick=(comp,face,point.copy(),now)
        self.hover_row=None;self.hover_context=None;self.clicked_pick=None
        if self.action()==0 and self.series.value:self.stage()
        return True
    def consume_click(self):
        pick=self.clicked_pick;self.clicked_pick=None
        if not pick or time.monotonic()-pick[4]>2.:return False
        return self.accept_pick(*pick)
    def select_face(self):
        if self.faces.selectionCount:
            selection=self.faces.selection(0)
            if self.action()==1:
                decal=adsk.fusion.Decal.cast(selection.entity)
                if decal:
                    found=sticker_edit_index(self.items,decal)
                    if found is None:raise ValueError('Selecciona una pegatina creada por LDHconnect.')
                    self.target.listItems.item(found+1).isSelected=True;self.load_existing();return
                if not self.existing():raise ValueError('Selecciona primero la pegatina que quieres mover.')
            # A confirmed point survives preselection end, rollback and focus
            # changes. The active selection input is only a way to pick a point.
            if self.clicked_pick and time.monotonic()-self.clicked_pick[4]<=2.:
                pick=self.clicked_pick;self.clicked_pick=None
                return self.accept_pick(*pick)
            comp,face,point,fallback=sticker_face(self.design,selection)
            return self.accept_pick(comp,face,point,fallback)
        # Fusion can empty the input while refreshing custom graphics. That
        # must not erase a sticker already fixed by a click.
        return self.consume_click()
    def load_existing(self):
        self.context=None;self.following=False;self.hover_row=None;self.hover_context=None;selected=self.existing()
        if not selected:return
        comp,d=selected;self.original_visible=self.initial_visibility.get(d.name,d.isLightBulbOn);parts=d.name[len(_STICKER_PREFIX):].split(' | ')
        if len(parts)<3:raise ValueError('Pegatina sin datos de edicion.')
        raw=parts[0].replace('\\n','\n');left=right=0
        self.kind.listItems.item({'Amarillo':0,'Azul':1,'Rojo':2}.get(parts[1],0)).isSelected=True
        try:
            left,right=map(int,next(p[8:] for p in parts[3:] if p.startswith('flechas=')).split(','))
            if not (0<=left<len(_STICKER_ARROWS) and 0<=right<len(_STICKER_ARROWS)):raise ValueError('Flechas no validas')
            if left and raw.startswith(_STICKER_ARROWS[left]):raw=raw[1:].lstrip()
            if right and raw.endswith(_STICKER_ARROWS[right]):raw=raw[:-1].rstrip()
        except (StopIteration,ValueError,TypeError):left=right=0;raw=parts[0].replace('\\n','\n')
        self.left.listItems.item(left).isSelected=True;self.right.listItems.item(right).isSelected=True
        self.legacy_length=not any(p.startswith('largoauto=') for p in parts[3:])
        self.auto_length.value='largoauto=1' in parts[3:]
        self.text.text=raw
        # Read native transform, including edits made before this update.
        point,vx,vy,vz=d.transform.getAsCoordinateSystem()
        w,h=vx.length*10,vy.length*10
        if min(w,h)<1:
            ratio=max(1.,1/min(w,h));w*=ratio;h*=ratio
        # J70 stores the unfitted target dimensions, so a decal can recover
        # its original size when reopened and moved to another face.
        try:
            goal=next(p[9:] for p in parts[3:] if p.startswith('objetivo='))
            w,h=sticker_requested_dimensions(*goal.split('x',1))
        except (StopIteration,ValueError,TypeError):pass
        self.width.value=str(round(w,4));self.height.value=str(round(h/sticker_line_factor(self.rendered()),4))
        if not d.faces:raise ValueError('Pegatina sin cara valida.')
        face=d.faces[0];axes=sticker_axes(face,point);x,y,_,_=axes;direction=_st_unit(_st_xyz(vx))
        angle=math.atan2(_st_dot(direction,y),_st_dot(direction,x))
        # Editing must preserve the actual native decal's orientation even
        # when the camera has moved since its original placement.
        self.configure(comp,face,point,angle,axes)
    def row_at(self,context,angle=0.,dx=0.,dy=0.):
        t,w,h=self.values(context,dx,dy);comp,face,point,axes=context
        fit=sticker_fit(face,point,axes,w,h,angle,dx,dy)
        return comp,face,fit,t,self.requested()
    def current(self):
        if not self.context:return None
        return self.row_at(self.context,self.angle.value,self.move_x.value,self.move_y.value)
    def start_follow(self):
        if self.action()==1 and not self.existing():raise ValueError('Selecciona primero la pegatina que quieres mover.')
        self.following=True;self.hover_row=None;self.hover_context=None;self.last_hover_context=None;self.clicked_pick=None;self.hover_time=0.
        self.clear_graphics('hover_graphics')
        # Entering follow mode means choosing a new placement, not saving
        # the previous unfixed location. Pending series rows remain intact.
        self.faces.clearSelection();self.faces.hasFocus=True
    def stop_follow(self):
        self.following=False;self.hover_row=None;self.hover_context=None
        self.clear_graphics('hover_graphics')
    def clear_graphics(self,attr):
        group=getattr(self,attr,None)
        setattr(self,attr,None)
        if group is not None and group.isValid:group.deleteMe()
    def close_graphics(self):
        self.clear_graphics('hover_graphics');self.clear_graphics('fixed_graphics')
        self.app.activeViewport.refresh()
    def draw_graphics(self,attr,rows,redraw=True):
        self.clear_graphics(attr)
        if rows:
            group=self.design.rootComponent.customGraphicsGroups.add()
            if group is None:raise ValueError('Fusion no pudo crear la previsualizacion grafica.')
            setattr(self,attr,group)
            group.isSelectable=False
            try:
                for row in rows:sticker_graphic_row(group,row,self.root_context(row[0]))
            except Exception:
                self.clear_graphics(attr);raise
        if redraw:self.app.activeViewport.refresh()
    def draw_fixed(self):
        # Hover is separate, so previously staged stickers do not disappear
        # or get rebuilt for every movement of the mouse.
        current=self.current() if not self.following else None
        rows=list(self.pending) if self.action()==0 else []
        if current and self.action() in (0,1):rows.append(current)
        self.draw_graphics('fixed_graphics',rows)

    def hover(self,args):
        # Use Fusion's own front-face preselection and 3D pick. No invisible
        # ray hits, no document changes outside the normal preview transaction.
        if self.closed or self.busy or not self.following or self.action() not in (0,1) or self.app.activeDocument!=self.doc:return
        if self.action()==1 and not self.existing():return
        if not args.activeInput or args.activeInput.id!=self.faces.id:return
        now=time.monotonic()
        if now-self.hover_time<.15:return
        self.hover_time=now
        try:
            comp,face,point,fallback=sticker_face(self.design,args.selection)
            # Never follow an arbitrary fallback center when the mouse pick
            # cannot be resolved. Native click still has its safe fallback.
            if fallback:raise ValueError('Punto de cursor no disponible.')
            cached=self.hover_context
            axes=cached[3] if cached and cached[0]==comp and cached[1]==face else sticker_axes(face,point)
            axes=sticker_view_axes(self.app,axes,self.root_context(comp))
            ctx=(comp,face,point,axes)
            row=self.row_at(ctx,self.angle.value if self.context else 0.)
        except Exception:
            self.clear_hover();return
        self.hover_context=ctx;self.last_hover_context=ctx;self.hover_row=row
        self.busy=True
        try:
            self.draw_graphics('hover_graphics',[row])
            self.help.text='Pulsa para fijar. Cara %.2f mm | Pegatina %.2f x %.2f mm. Pendientes: %d'%(sticker_face_height(point,axes),row[2][-2],row[2][-1],len(self.pending))
            self.graphics_error=None
        except Exception as exc:
            self.graphics_error='Vista previa grafica: '+str(exc)
            self.help.text=self.graphics_error+' | Pulsa la cara para fijar y Aplicar.'
        finally:self.busy=False
    def clear_hover(self,redraw=True):
        if self.busy or self.closed:return
        had=self.hover_row is not None or self.hover_graphics is not None
        self.hover_row=None;self.hover_context=None
        self.clear_graphics('hover_graphics')
        if had and redraw:self.app.activeViewport.refresh()

    def refresh(self):
        a=self.action();self.target.isVisible=a in (1,2,3);self.faces.isVisible=a in (0,1)
        for x in (self.kind,self.text,self.width,self.height,self.image,self.left,self.right,self.auto_length):x.isVisible=a in (0,1)
        self.width.isVisible=a in (0,1) and not self.auto_length.value
        self.auto.isVisible=a==0 and self.color()=='Amarillo';self.add.isVisible=a==0;self.undo.isVisible=a==0;self.series.isVisible=a==0
        self.follow.isVisible=a in (0,1);self.follow.isEnabled=a==0 or bool(self.existing())
        # Fusion CommandInput.name is read-only. Keep the button name fixed.
        self.add.isEnabled=bool(self.context) and a==0 and not self.following;self.undo.isEnabled=bool(self.pending)
        for h in self.handles:h.isVisible=a in (0,1) and self.context is not None and not self.following
        if a==0:msg='Largo automatico segun texto y flechas. Alto base 40 mm por renglon; crece con el texto. Pulsa para fijar y arrastra Escala proporcional para cambiar el tamano. Fijar y colocar otra permite repetir en la misma cara. Serie fija con cada clic sin ajuste individual. Pendientes: '+str(len(self.pending))
        elif a==1:msg='Edita texto, largo, alto, giro y escala. Mover / detener permite elegir otra superficie. Aplicar y continuar guarda la edicion. Cerrar descarta solo cambios sin aplicar.'
        elif a==2:msg='Selecciona una pegatina para alternar su visibilidad.'
        elif a==3:msg='Selecciona una pegatina para eliminarla.'
        else:msg='Exporta el JSON de prueba. ESKALA aun no importa calcomanias.'
        if a in (0,1):
            try:
                t,w,h=self.values();row=self.current()
                if row:
                    w2,h2=row[2][-2:];msg+='\nAncho local cara: %.2f mm. Pegatina: %.2f x %.2f mm.'%(sticker_face_height(self.context[2],self.context[3],self.move_x.value,self.move_y.value),w2,h2)
                    if getattr(self,'pick_fallback',False):msg+='\nPunto recuperado en la cara; puedes moverlo con las flechas.'
                    w,h=w2,h2
                self.image.imageFile=sticker_file(t,self.color(),w,h)
                self.image.scaleFactor=min(.36,185./sticker_raster_size(w,h)[0])
            except Exception as exc:msg+='\n'+str(exc)
        if a in (0,1):
            if not self.following and self.context:msg='PEGATINA FIJADA. Aplicar para guardar o ajustar con los controles.\n'+msg
            msg=('Movimiento sobre superficies: ACTIVO.\n' if self.following else 'Movimiento sobre superficies: DETENIDO.\n')+msg
        msg+='\nAplicar y continuar guarda y abre de nuevo el panel. Cerrar termina la herramienta.'
        if self.graphics_error:msg+='\n'+self.graphics_error
        self.help.text=msg
    def stage(self):
        row=self.current()
        if not row:raise ValueError('Selecciona el punto de pegado.')
        self.pending.append(row)
        if self.color()=='Amarillo' and self.auto.value and self.text.text.strip():self.text.text=sticker_label(self.text.text,1,True)
        self.context=None;self.start_follow()
    def validate(self):
        a=self.action()
        clicked=self.clicked_pick is not None and time.monotonic()-self.clicked_pick[4]<=2.
        if a==0:return bool(self.pending or clicked or (not self.following and self.current()))
        if a==1:return bool(self.existing() and (clicked or (not self.following and self.current())))
        if a in (2,3):return bool(self.existing())
        return bool(self.items)
    def rows(self,preview=False):
        row=self.hover_row if preview and self.following and self.hover_row else (self.current() if not self.following else None)
        if self.action()==0:return self.pending+([row] if row else [])
        if self.action()==1:return [row] if row else []
        return []
    def preview(self):
        # executePreview is not a mouse tracking mechanism. Rebuild only
        # non-selectable graphics if Fusion requests a regular input preview.
        if self.closed:return
        # Fusion may send select after inputChanged. Consume that click here
        # before drawing. executePreview recreates graphics after rollback.
        if self.clicked_pick:
            before=self.busy;self.busy=True
            try:
                if self.consume_click():self.refresh()
            finally:self.busy=before
        self.draw_fixed()
        if self.following and self.hover_row:
            self.draw_graphics('hover_graphics',[self.hover_row])
        else:self.clear_graphics('hover_graphics')
    def execute(self):
        a=self.action();ui=self.app.userInterface
        if self.clicked_pick:
            self.busy=True
            try:self.consume_click()
            finally:self.busy=False
        if not self.validate():raise ValueError('Revisa los datos y la seleccion.')
        self.close_graphics();resume_target=None
        if a in (0,1):
            old=self.existing()[1] if a==1 else None;made=[];rows=self.rows()
            try:
                for comp,face,fit,t,requested in rows:made.append(sticker_create_fit(comp,face,fit,t,requested))
                if old:
                    made[0].isLightBulbOn=getattr(self,'original_visible',old.isLightBulbOn)
                    if not old.deleteMe():raise ValueError('No se pudo sustituir la pegatina anterior.')
                    resume_target=made[0]
            except Exception:
                for d in reversed(made):
                    if d.isValid:d.deleteMe()
                raise
            if a==0:
                last=rows[-1][3];goal=rows[-1][4];left,right,auto_length=goal[2:5]
                if left:last=last[1:].lstrip()
                if right:last=last[:-1].rstrip()
                _STICKER_DEFAULTS.update(text=sticker_label(last,1,True) if self.auto.value and last else last,width=goal[0],height=str(goal[1]/sticker_line_factor(rows[-1][3])),angle=0.,auto=self.auto.value,color=goal[5],auto_length=auto_length,left=left,right=right)
        elif a==2:
            d=self.existing()[1];d.isLightBulbOn=not d.isLightBulbOn;resume_target=d
        elif a==3:
            if not self.existing()[1].deleteMe():raise ValueError('No se pudo eliminar la pegatina.')
        else:
            dlg=ui.createFileDialog();dlg.title='Guardar prueba de pegatinas ESKALA';dlg.filter='JSON (*.json)';dlg.initialFilename='ESKALA_PEGATINAS.json'
            if dlg.showSave()==adsk.core.DialogResults.DialogOK:
                path=dlg.filename if dlg.filename.lower().endswith('.json') else dlg.filename+'.json'
                count=sticker_export_manifest(self.design,path)
                ui.messageBox(str(count)+' pegatinas visibles exportadas para la prueba.\n'+path,'LDHconnect '+VERSION)
        return {'mode':a,'target':resume_target,'series':bool(self.series.value)}

class StickerChanged(adsk.core.InputChangedEventHandler):
    def __init__(self,s):super().__init__();self.s=s
    def notify(self,args):
        s=self.s
        if s.busy:return
        s.busy=True
        try:
            id=args.input.id
            if id=='sticker_mode':
                if s.pending and s.action()!=0:
                    s.mode.listItems.item(0).isSelected=True;s.help.text='Aplica o quita las pegatinas pendientes antes de cambiar de accion.';return
                s.stop_follow();s.faces.clearSelection();s.context=None;s.clicked_pick=None;s.last_hover_context=None;s.accepted_pick=None
                s.faces.clearSelectionFilter();s.faces.addSelectionFilter('PlanarFaces')
                if s.action()==0:s.start_follow()
                if s.action()==1:
                    s.faces.addSelectionFilter('Decals');s.load_existing()
            elif id=='sticker_target' and s.action()==1:s.load_existing()
            elif id=='sticker_faces':s.select_face()
            elif id=='sticker_scale':
                # Preserve the fitted aspect during a drag; manual length
                # and maximum height remain independently editable.
                w,h=sticker_scaled_dimensions(s.scale.value*10.,s.scale_ratio)
                s.width.value=format(w,'.8g');s.height.value=format(h/sticker_line_factor(s.rendered()),'.8g');s.hover_row=None
            elif id in ('sticker_width','sticker_height','sticker_dx','sticker_dy','sticker_angle'):
                s.hover_row=None
                if s.context and not s.following:s.sync_scale_handle()
            elif id in ('sticker_kind','sticker_text','sticker_left','sticker_right','sticker_auto_length'):
                if id=='sticker_kind' and s.color()!='Amarillo':s.auto.value=False
                s.hover_row=None
                if id=='sticker_auto_length':s.legacy_length=False
                elif s.action()==1 and getattr(s,'legacy_length',False):
                    s.auto_length.value=True;s.legacy_length=False
                if id=='sticker_text' and s.action()==0 and not re.search(r'\d+$',s.text.text.strip()):s.auto.value=False
                if id=='sticker_auto_length' and not s.auto_length.value:
                    w,h=sticker_requested_dimensions('1',s.height.value)
                    s.width.value=format(sticker_natural_width(s.rendered(),min(1000.,h*sticker_line_factor(s.rendered()))),'.8g')
                if s.context and not s.following:s.sync_scale_handle()
            elif id=='sticker_follow':
                if s.following:s.stop_follow()
                else:s.start_follow()
                s.follow.value=False
            elif id=='sticker_add':
                s.stage();s.add.value=False
            elif id=='sticker_undo':
                if s.pending:
                    row=s.pending.pop()
                    if s.auto.value:
                        raw=row[3];left,right,_=row[4][2:5]
                        if left:raw=raw[1:].lstrip()
                        if right:raw=raw[:-1].rstrip()
                        s.text.text=raw
                s.undo.value=False
            s.graphics_error=None
            s.refresh()
            # Fixed graphics are created in executePreview, not inputChanged.
            # Fusion may reset selections when graphics/model state is changed
            # from an input event; the stored click must remain independent.
        except Exception as exc:
            if args.input.id=='sticker_faces' and s.context is None:
                s.add.isEnabled=False
                for handle in s.handles:handle.isVisible=False
            s.graphics_error='PEGATINAS '+VERSION+': '+str(exc)
            s.help.text=s.graphics_error
        finally:s.busy=False
class StickerSelect(adsk.core.SelectionEventHandler):
    def __init__(self,s):super().__init__();self.s=s
    def notify(self,args):
        try:self.s.remember_click(args)
        except Exception as exc:self.s.help.text='Punto de pegado: '+str(exc)
class StickerHover(adsk.core.SelectionEventHandler):
    def __init__(self,s,end=False):super().__init__();self.s=s;self.end=end
    def notify(self,args):
        try:
            if self.end:self.s.clear_hover()
            else:self.s.hover(args)
        except Exception as exc:
            self.s.help.text='Desplazamiento: '+str(exc)
class StickerClose(adsk.core.CommandEventHandler):
    def __init__(self,s,destroy=False):super().__init__();self.s=s;self.destroy=destroy
    def notify(self,args):
        global _sticker_continue_queue
        if self.destroy:self.s.closed=True
        self.s.hover_row=None;self.s.hover_context=None
        try:self.s.close_graphics()
        except Exception as exc:
            try:self.s.app.log('LDH PEGATINAS limpieza: '+str(exc))
            except Exception:pass
        if self.destroy and self.s.resume is not None:
            # Only a successful execute arms continuation; cancel/escape never does.
            settings=self.s.resume;self.s.resume=None
            if _sticker_continue_event is not None:
                _sticker_continue_queue=(self.s.doc,settings,0)
                if not self.s.app.fireCustomEvent(_sticker_continue_id):
                    _sticker_continue_queue=None
class StickerPreview(adsk.core.CommandEventHandler):
    def __init__(self,s):super().__init__();self.s=s
    def notify(self,args):
        args.isValidResult=False
        try:self.s.preview()
        except Exception as exc:self.s.help.text='Vista previa: '+str(exc)
class StickerValidate(adsk.core.ValidateInputsEventHandler):
    def __init__(self,s):super().__init__();self.s=s
    def notify(self,args):
        try:args.areInputsValid=self.s.validate()
        except Exception:args.areInputsValid=False
class StickerExecute(adsk.core.CommandEventHandler):
    def __init__(self,s):super().__init__();self.s=s
    def notify(self,args):
        self.s.resume=None
        try:self.s.resume=self.s.execute()
        except Exception as exc:self.s.app.userInterface.messageBox('Pegatinas: '+str(exc),'LDHconnect '+VERSION)


class StickerResumeMode(adsk.core.CommandEventHandler):
    def __init__(self,session,settings):super().__init__();self.session=session;self.settings=settings;self.done=False
    def notify(self,args):
        if self.done:return
        self.done=True;s=self.session;s.busy=True
        try:
            mode=self.settings['mode'];s.series.value=self.settings['series']
            if mode==0:return
            s.stop_follow();s.mode.listItems.item(mode).isSelected=True
            target=self.settings.get('target')
            if target is not None:
                idx=sticker_edit_index(s.items,target)
                if idx is not None:s.target.listItems.item(idx+1).isSelected=True
            if mode==1:
                s.faces.addSelectionFilter('Decals');s.load_existing();s.draw_fixed()
            s.refresh()
        except Exception as exc:s.help.text='Continuar: '+str(exc)
        finally:s.busy=False


# Direct GLB for ESKALA. CAD cm -> glTF metres, right-handed Y up.
ESKALA_URL = 'https://romanfreebiker.github.io/fusion-vr-studio/'


def eskala_axis(v):
    return (v[0], v[2], -v[1])


def eskala_transform(origin, axes, v, point=True):
    return tuple((origin[i] if point else 0.)+sum(axes[j][i]*v[j] for j in range(3)) for i in range(3))


def eskala_contexts(design):
    root=design.rootComponent
    yield root,None,((0.,0.,0.),((1.,0.,0.),(0.,1.,0.),(0.,0.,1.)))
    for occ in root.allOccurrences:
        if not occ.isVisible:continue
        origin,x,y,z=occ.transform2.getAsCoordinateSystem()
        yield occ.component,occ,(_st_xyz(origin),tuple(_st_xyz(v) for v in (x,y,z)))


def eskala_srgb_linear(x):
    x=max(0.,min(1.,x));return x/12.92 if x<=.04045 else ((x+.055)/1.055)**2.4


class EskalaGLB:
    def __init__(self):
        self.bin=bytearray();self.g={'asset':{'version':'2.0','generator':'LDHconnect '+VERSION},'scene':0,
            'scenes':[{'name':'LDHconnect_Y_UP','nodes':[],'extras':{'ldhDirect':True,'ldhAxis':'Y','unit':'m'}}],
            'nodes':[],'meshes':[],'materials':[],'accessors':[],'bufferViews':[],'buffers':[]}
        self.material_keys={};self.image_keys={};self.body_count=0;self.sticker_count=0;self.triangles=0
        self.bounds_min=[float('inf')]*3;self.bounds_max=[-float('inf')]*3;self.warnings=set()
    def view(self,data,target=None):
        self.bin.extend(b'\0'*((-len(self.bin))%4));i=len(self.g['bufferViews']);v={'buffer':0,'byteOffset':len(self.bin),'byteLength':len(data)}
        if target:v['target']=target
        self.g['bufferViews'].append(v);self.bin.extend(data);return i
    def accessor(self,vals,dim,component=5126,bounds=False):
        from array import array
        import sys
        if len(vals)%dim or not vals:raise ValueError('Datos GLB incompletos.')
        a=array('f' if component==5126 else 'I',vals)
        if sys.byteorder!='little':a.byteswap()
        v={'bufferView':self.view(a.tobytes(),34963 if component==5125 else 34962),'componentType':component,'count':len(vals)//dim,'type':{1:'SCALAR',2:'VEC2',3:'VEC3'}[dim]}
        if bounds:v.update(min=[min(a[i::dim]) for i in range(dim)],max=[max(a[i::dim]) for i in range(dim)])
        self.g['accessors'].append(v);return len(self.g['accessors'])-1
    def material(self,name,rgba,sticker=None):
        key=(name,tuple(rgba),hashlib.sha256(sticker).hexdigest() if sticker else '')
        if key in self.material_keys:return self.material_keys[key]
        if sticker:
            digest=key[2]
            if digest not in self.image_keys:
                self.g.setdefault('images',[]).append({'bufferView':self.view(sticker),'mimeType':'image/png'})
                self.g.setdefault('samplers',[{'magFilter':9729,'minFilter':9987,'wrapS':33071,'wrapT':33071}])
                self.g.setdefault('textures',[]).append({'sampler':0,'source':len(self.g['images'])-1});self.image_keys[digest]=len(self.g['textures'])-1
            self.g['extensionsUsed']=['KHR_materials_unlit']
            m={'name':name,'pbrMetallicRoughness':{'baseColorFactor':[1,1,1,rgba[3]],'baseColorTexture':{'index':self.image_keys[digest]},'metallicFactor':0,'roughnessFactor':1},'extensions':{'KHR_materials_unlit':{}},'alphaMode':'MASK' if rgba[3]>=.999 else 'BLEND','doubleSided':False}
            if rgba[3]>=.999:m['alphaCutoff']=.1
        else:
            metal=any(t in name.lower() for t in ('steel','acero','aluminium','aluminio','stainless','iron','hierro','galvaniz')) and not any(t in name.lower() for t in ('paint','pintura','ral','enamel'))
            m={'name':name,'pbrMetallicRoughness':{'baseColorFactor':[eskala_srgb_linear(x) for x in rgba[:3]]+[rgba[3]],'metallicFactor':.5 if metal else 0.,'roughnessFactor':.45 if metal else .8},'doubleSided':True}
            if rgba[3]<.999:m['alphaMode']='BLEND'
        self.g['materials'].append(m);idx=len(self.g['materials'])-1;self.material_keys[key]=idx;return idx
    def primitive(self,positions,normals,indices,uv,material,physical=True):
        if len(positions)!=len(normals) or len(positions)//3*2!=len(uv) or len(indices)%3 or min(indices)<0 or max(indices)>=len(positions)//3:raise ValueError('Triangulacion GLB no valida.')
        if not all(math.isfinite(x) for x in positions+normals+uv):raise ValueError('Coordenadas GLB no validas.')
        p=self.accessor(positions,3,bounds=True)
        if physical:
            a=self.g['accessors'][p];self.bounds_min=[min(x,y) for x,y in zip(self.bounds_min,a['min'])];self.bounds_max=[max(x,y) for x,y in zip(self.bounds_max,a['max'])];self.triangles+=len(indices)//3
        return {'attributes':{'POSITION':p,'NORMAL':self.accessor(normals,3),'TEXCOORD_0':self.accessor(uv,2)},'indices':self.accessor(indices,1,5125),'material':material,'mode':4}
    def mesh_node(self,name,primitives,parent=None,extra=None):
        if not primitives:return None
        self.g['meshes'].append({'name':name,'primitives':primitives});node={'name':name,'mesh':len(self.g['meshes'])-1}
        if extra:node['extras']=extra
        i=len(self.g['nodes']);self.g['nodes'].append(node)
        if parent is None:self.g['scenes'][0]['nodes'].append(i)
        else:self.g['nodes'][parent].setdefault('children',[]).append(i)
        return i
    def sticker(self,name,center,x,y,n,png,opacity,parent):
        # Native decal axes include dimensions in cm. Preserve flip and rotation.
        n=_st_unit(n);offset=_st_mul(n,.002) # 0.02 mm, only in visual layer
        pos=[];normal=[]
        for a,b in ((-.5,-.5),(.5,-.5),(.5,.5),(-.5,.5)):
            pos.extend(_st_mul(eskala_axis(_st_add(_st_add(center,offset),_st_add(_st_mul(x,a),_st_mul(y,b)))),.01));normal.extend(eskala_axis(n))
        idx=[0,1,2,0,2,3] if _st_dot(_st_cross(x,y),n)>0 else [0,2,1,0,3,2]
        mat=self.material('LDH_STICKER', (1.,1.,1.,max(0.,min(1.,opacity))),png)
        prim=self.primitive(pos,normal,idx,[0,1,1,1,1,0,0,0],mat,False)
        self.mesh_node(name,[prim],parent,{'ldhSticker':True});self.sticker_count+=1
    def write(self,path):
        if not self.body_count or not self.triangles:raise ValueError('No hay geometria visible para exportar.')
        self.bin.extend(b'\0'*((-len(self.bin))%4));self.g['buffers']=[{'byteLength':len(self.bin)}]
        self.g['scenes'][0]['extras'].update(stickers=self.sticker_count,bodies=self.body_count,dimensionsMm=[round((b-a)*1000,3) for a,b in zip(self.bounds_min,self.bounds_max)])
        raw=json.dumps(self.g,ensure_ascii=False,separators=(',',':'),allow_nan=False).encode('utf-8');raw+=b' '*((-len(raw))%4)
        total=12+8+len(raw)+8+len(self.bin)
        if total>75*1048576:raise ValueError('El GLB supera el limite actual de ESKALA (75 MB). No se ha reducido la calidad.')
        tmp=Path(str(path)+'.'+uuid.uuid4().hex+'.tmp')
        try:
            with tmp.open('wb') as f:f.write(struct.pack('<III',0x46546c67,2,total));f.write(struct.pack('<II',len(raw),0x4e4f534a));f.write(raw);f.write(struct.pack('<II',len(self.bin),0x004e4942));f.write(self.bin)
            os.replace(str(tmp),str(path))
        finally:
            if tmp.exists():tmp.unlink()
        return self.g['scenes'][0]['extras']


def eskala_surface_alpha(alpha,appearance,name,builder):
    # Preserve genuine partial alpha. For a zero swatch, only explicit
    # transparency data can override the opaque fallback.
    alpha=max(0.,min(1.,float(alpha)))
    if alpha>0.:return alpha
    if appearance is not None:
        try:
            props=appearance.appearanceProperties
            prop=adsk.core.FloatProperty.cast(props.itemById('generic_transparency'))
            if prop is not None:
                transparency=float(prop.value)
                if math.isfinite(transparency) and 0.<transparency<=1.:
                    return 1.-transparency
        except Exception:pass
    builder.warnings.add(name+' (alpha de color 0 corregido)')
    return 1.


def eskala_appearance(face,body,occ,builder):
    app=None
    # Prefer face appearance; the occurrence proxy reflects instance overrides.
    try:
        obj=face.createForAssemblyContext(occ) if occ and face else face
        app=obj.appearance if obj else None
    except Exception:pass
    if app is None:
        try:app=body.appearance
        except Exception:pass
    name=str(getattr(app,'name','') or 'Material sin apariencia')
    color=None
    if app:
        try:color=app.color
        except Exception:pass
        if color is None:
            try:
                for key in ('opaque_albedo','metal_f0','transparent_color','generic_diffuse'):
                    p=adsk.core.ColorProperty.cast(app.appearanceProperties.itemById(key))
                    if p:color=p.value;break
            except Exception:pass
        try:
            if app.hasTexture:builder.warnings.add(name)
        except Exception:pass
    if color is None:
        builder.warnings.add(name);rgb=(.49,.51,.53,1.)
    else:
        rgb=tuple(float(getattr(color,key,255))/255 for key in ('red','green','blue','opacity'))
    # Fusion can return alpha=0 for opaque appearance swatches (paint,
    # concrete, etc.). A visible body must not disappear because of that.
    alpha=eskala_surface_alpha(rgb[3],app,name,builder)
    try:alpha*=max(0.,min(1.,float(body.visibleOpacity)))
    except Exception:pass
    return builder.material(name,rgb[:3]+(alpha,))


def eskala_append_mesh(bucket,mesh,transform):
    origin,axes=transform
    xyzs=list(mesh.nodeCoordinatesAsDouble);ns=list(mesh.normalVectorsAsDouble);ix=list(mesh.nodeIndices)
    if not ix or not xyzs:raise ValueError('Fusion devolvio una malla vacia.')
    if len(ns)!=len(xyzs):raise ValueError('Fusion no devolvio normales por vertice.')
    positions,normals,indices,uv=bucket;start=len(positions)//3
    for k in range(0,len(xyzs),3):
        p=_st_mul(eskala_axis(eskala_transform(origin,axes,xyzs[k:k+3])),.01)
        n=_st_unit(eskala_axis(eskala_transform(origin,axes,ns[k:k+3],False)))
        positions.extend(p);normals.extend(n)
        # ESKALA library maps use one UV unit per metre; project on dominant axis.
        a=max(range(3),key=lambda j:abs(n[j]));u,v=((p[2],p[1]),(p[0],p[2]),(p[0],p[1]))[a];uv.extend((u,v))
    if _st_dot(_st_cross(axes[0],axes[1]),axes[2])<0:
        for k in range(0,len(ix),3):indices.extend((start+ix[k],start+ix[k+2],start+ix[k+1]))
    else:indices.extend(start+i for i in ix)


# Validate each exported body's world-space envelope against Fusion's assembly proxy.
_ESKALA_IDENTITY=((0.,0.,0.),((1.,0.,0.),(0.,1.,0.),(0.,0.,1.)))


def eskala_body_bounds(proxy):
    box=getattr(proxy,'preciseBoundingBox',None) or proxy.boundingBox
    lo,hi=_st_xyz(box.minPoint),_st_xyz(box.maxPoint)
    return ((lo[0]*.01,lo[2]*.01,-hi[1]*.01),(hi[0]*.01,hi[2]*.01,-lo[1]*.01))


def eskala_check_bounds(buckets,expected,tol=.001):
    actual=[]
    for axis in range(3):
        coords=[p[axis::3] for p,n,i,uv in buckets.values() if p]
        if not coords:return False
        actual.append((min(min(v) for v in coords),max(max(v) for v in coords)))
    return all(abs(actual[k][j]-expected[j][k])<=tol for k in range(3) for j in range(2))


def eskala_body_mesh(builder,proxy,body,occ,transform,is_mesh,assembly=False):
    buckets={}
    if is_mesh:
        mat=eskala_appearance(None,proxy,occ,builder)
        eskala_append_mesh(buckets.setdefault(mat,([],[],[],[])),body.displayMesh,transform)
    else:
        for face in body.faces:
            # A face already in assembly context must not be proxied again.
            mat=eskala_appearance(face,proxy,None if assembly else occ,builder)
            calc=face.meshManager.createMeshCalculator()
            calc.surfaceTolerance=.005;calc.maxNormalDeviation=math.radians(8)
            eskala_append_mesh(buckets.setdefault(mat,([],[],[],[])),calc.calculate(),transform)
    return buckets


def eskala_export_glb(design,path,progress=None):
    builder=EskalaGLB();contexts=list(eskala_contexts(design));jobs=[]
    for comp,occ,transform in contexts:
        # Enumerate native component bodies once per occurrence; never deduplicate
        # repeated instances, and always obtain their actual assembly visibility.
        for is_mesh,collection in ((False,comp.bRepBodies),(True,comp.meshBodies)):
            for native in collection:
                proxy=native.createForAssemblyContext(occ) if occ else native
                if proxy is None:raise ValueError('No se pudo acceder a la instancia '+native.name)
                if not proxy.isVisible:continue
                try:
                    if proxy.visibleOpacity<=0:continue
                except AttributeError:pass
                jobs.append((proxy,native,occ,transform,is_mesh))
    for index,(proxy,body,occ,transform,is_mesh) in enumerate(jobs):
        if progress:progress(index,len(jobs),proxy.name)
        expected=eskala_body_bounds(proxy)
        # Native geometry is in component coordinates. Apply the occurrence
        # transform exactly once. If Fusion supplies inconsistent coordinates,
        # retry using the actual assembly-context mesh without a second transform.
        buckets=eskala_body_mesh(builder,proxy,body,occ,transform,is_mesh)
        if not eskala_check_bounds(buckets,expected):
            if occ:
                buckets=eskala_body_mesh(builder,proxy,proxy,occ,_ESKALA_IDENTITY,is_mesh,True)
            if not eskala_check_bounds(buckets,expected):
                raise ValueError('Posicion de malla no coincide con Fusion: '+(occ.fullPathName+' / ' if occ else '')+proxy.name+'. Exportacion detenida para evitar un montaje incorrecto.')
        prims=[builder.primitive(p,n,i,uv,mat) for mat,(p,n,i,uv) in buckets.items()]
        name=(occ.fullPathName+' / ' if occ else '')+proxy.name
        builder.mesh_node(name+' [LDH '+str(index+1)+']',prims);builder.body_count+=1
    if builder.body_count!=len(jobs):raise ValueError('Numero de cuerpos exportados incoherente.')
    # Stickers are real textures inside the GLB, but on a separate visual layer.
    layer=len(builder.g['nodes']);builder.g['nodes'].append({'name':'LDH_STICKER_LAYER','extras':{'ldhStickerLayer':True},'children':[]});builder.g['scenes'][0]['nodes'].append(layer)
    with tempfile.TemporaryDirectory(prefix='ldh_glb_decals_') as folder:
        for comp,occ,(origin,axes) in contexts:
            for d in comp.decals:
                if not d.name.startswith(_STICKER_PREFIX) or not d.isLightBulbOn:continue
                visible_decal=d.createForAssemblyContext(occ) if occ else d
                if not visible_decal or not visible_decal.isVisible:continue
                if not d.faces:raise ValueError('Pegatina sin cara: '+d.name)
                if not all((f.body.createForAssemblyContext(occ) if occ else f.body).isVisible for f in d.faces):continue
                if not all(adsk.core.Plane.cast(f.geometry) for f in d.faces):raise ValueError('Pegatina no plana: '+d.name)
                p,x,y,n=d.transform.getAsCoordinateSystem()
                fn=os.path.join(folder,uuid.uuid4().hex+'.png')
                if not d.saveImage(fn):raise ValueError('No se pudo recuperar la imagen: '+d.name)
                png=Path(fn).read_bytes()
                if not png.startswith(b'\x89PNG\r\n\x1a\n'):raise ValueError('Imagen de pegatina no PNG: '+d.name)
                builder.sticker(d.name,eskala_transform(origin,axes,_st_xyz(p)),*(eskala_transform(origin,axes,_st_xyz(v),False) for v in (x,y,n)),png,float(d.opacity),layer)
    if not builder.sticker_count:builder.g['nodes'].pop();builder.g['scenes'][0]['nodes'].remove(layer)
    result=builder.write(path);result['triangles']=builder.triangles;result['warnings']=sorted(builder.warnings);return result


def eskala_open_draft(path,title):
    # Direct browser reception; the GLB never leaves this PC until explicitly saved.
    from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
    from threading import Thread, Timer
    from urllib.parse import urlencode
    import shutil
    path=Path(path).resolve()
    size=path.stat().st_size
    if not 20<=size<=75*1048576:
        raise ValueError('GLB fuera del limite de recepcion de ESKALA: '+str(path))
    nonce=uuid.uuid4().hex
    origin='https://romanfreebiker.github.io'
    route='/glb/'+nonce
    class Receiver(BaseHTTPRequestHandler):
        def log_message(self,*args):pass
        def allowed(self):
            return self.path==route and self.headers.get('Origin')==origin and self.headers.get('Host')=='127.0.0.1:'+str(self.server.server_port)
        def cors(self):
            self.send_header('Access-Control-Allow-Origin',origin)
            self.send_header('Access-Control-Allow-Methods','GET, OPTIONS')
            self.send_header('Access-Control-Allow-Private-Network','true')
            self.send_header('Cache-Control','no-store')
            self.send_header('Vary','Origin')
        def do_OPTIONS(self):
            if not self.allowed():self.send_error(403);return
            self.send_response(204);self.cors();self.send_header('Content-Length','0');self.end_headers()
        def do_GET(self):
            if not self.allowed():self.send_error(403);return
            self.send_response(200);self.cors();self.send_header('Content-Type','model/gltf-binary');self.send_header('Content-Length',str(size));self.end_headers()
            try:
                with path.open('rb') as f:shutil.copyfileobj(f,self.wfile)
            except (OSError,ConnectionError):pass
    server=ThreadingHTTPServer(('127.0.0.1',0),Receiver)
    server.daemon_threads=True
    worker=Thread(target=server.serve_forever,daemon=True);worker.start()
    def close():
        server.shutdown();server.server_close()
    timer=Timer(600,close);timer.daemon=True;timer.start()
    url=ESKALA_URL+'?ldh_import=2#'+urlencode({'ldh-glb':nonce,'port':server.server_port,'name':path.name,'path':str(path)})
    try:
        if not webbrowser.open(url,new=2):raise RuntimeError('No se pudo abrir ESKALA.')
    except Exception:
        timer.cancel();close();eskala_open_draft_legacy(path,title)


def eskala_open_draft_legacy(path,title):
    # Browser handoff: the existing authorized ESKALA form receives a local
    # GLB, but publishing still requires the user's normal explicit button.
    nonce=uuid.uuid4().hex;data=base64.b64encode(Path(path).read_bytes()).decode('ascii')
    safe_title=json.dumps(Path(path).name,ensure_ascii=True).replace('<','\\u003c')
    url=ESKALA_URL+'?ldh_import=1#ldh-glb='+nonce
    html='''<!doctype html><meta charset="utf-8"><meta name="referrer" content="no-referrer"><title>LDHconnect - ESKALA</title><style>body{background:#101d2d;color:white;font:16px system-ui;max-width:680px;margin:50px auto;padding:24px}button{background:#167da9;color:white;font:600 16px system-ui;padding:14px;border:0;border-radius:8px}code{overflow-wrap:anywhere}</style><h1>ESKALA · Diseño preparado</h1><p>El GLB contiene las pegatinas. Abre la biblioteca para revisar y guardar.</p><button id="open">ABRIR ESKALA</button><p id="status" role="status">El archivo se mantiene guardado localmente.</p><p>Si el navegador no permite la transferencia, selecciona este GLB desde Añadir diseño:</p><code>'''+escape(str(path))+'''</code><script>
const nonce='''+json.dumps(nonce)+''', name='''+safe_title+''', target='''+json.dumps(url)+''', origin='https://romanfreebiker.github.io';let popup=null,sent=false,received=false,timer=null;
const status=document.getElementById('status');document.getElementById('open').onclick=()=>{sent=false;received=false;clearTimeout(timer);popup=window.open(target,'_blank');status.textContent=popup?'Conectando con ESKALA...':'El navegador bloqueó la ventana. Selecciona el GLB manualmente.';if(popup)timer=setTimeout(()=>{if(!received)status.textContent='Si ESKALA no ha recibido el diseño, selecciona el GLB guardado desde Añadir diseño.';},25000);};
window.addEventListener('message',e=>{if(e.origin!==origin||e.source!==popup||e.data?.nonce!==nonce)return;if(e.data.kind==='LDH_GLB_READY'&&!sent){sent=true;try{const raw=atob('''+json.dumps(data)+'''),buf=new Uint8Array(raw.length);for(let i=0;i<raw.length;i++)buf[i]=raw.charCodeAt(i);popup.postMessage({kind:'LDH_GLB_FILE',nonce,name,buffer:buf.buffer},origin,[buf.buffer]);status.textContent='Archivo transferido. Revisa ESKALA y pulsa Guardar diseño.';}catch(err){sent=false;status.textContent='No se pudo transferir. Selecciona el GLB manualmente.';}}else if(e.data.kind==='LDH_GLB_ACCEPTED'){received=true;clearTimeout(timer);status.textContent='ESKALA ha recibido el GLB. Guarda el diseño desde la biblioteca.';}else if(e.data.kind==='LDH_GLB_ERROR'){clearTimeout(timer);status.textContent='ESKALA no pudo cargar el archivo. Selecciónalo manualmente.';}});
</script>'''
    page=Path(path).with_suffix('.html');page.write_text(html,encoding='utf-8');webbrowser.open(page.as_uri())


class EskalaExportExecute(adsk.core.CommandEventHandler):
    def __init__(self,app,design,doc,mode,title):super().__init__();self.app=app;self.design=design;self.doc=doc;self.mode=mode;self.title=title
    def notify(self,args):
        ui=self.app.userInterface;dlg=None
        transfer=None
        try:
            if self.app.activeDocument!=self.doc:raise ValueError('El documento activo ha cambiado.')
            title=(re.sub(r'[\\/:*?"<>|\x00-\x1f]','_',self.title.value.strip() or 'Diseno').strip('. ') or 'Diseno')[:120].rstrip('. ')
            send=self.mode.selectedItem.index==1
            files=ldh_planos.linked_plan_files(self.doc) if send else []
            if files:
                ldh_planos.check_plan_files(files)
                source=self.doc.dataFile
                transfer=tempfile.TemporaryDirectory(prefix='LDH_ESKALA_')
                path=Path(transfer.name)/(title+'.glb')
            elif send:
                folder=Path(tempfile.mkdtemp(prefix='LDH_ESKALA_'));path=folder/(title+'.glb')
            else:
                fd=ui.createFileDialog();fd.title='Guardar GLB a escala 1:1';fd.filter='GLB (*.glb)';fd.initialFilename=title+'.glb'
                if fd.showSave()!=adsk.core.DialogResults.DialogOK:return
                path=Path(fd.filename)
                if path.suffix.lower()!='.glb':path=path.with_suffix('.glb')
            dlg=ui.createProgressDialog();dlg.isCancelButtonShown=True;dlg.show('ESKALA · Exportando GLB','Triangulando %v de %m',0,100,0)
            def report(i,n,name):
                dlg.progressValue=int(i/max(1,n)*95);dlg.message='Exportando '+name;adsk.doEvents()
                if dlg.wasCancelled:raise InterruptedError('Exportacion cancelada.')
            result=eskala_export_glb(self.design,path,report);dlg.progressValue=100;dlg.hide();dlg=None
            msg='GLB 1:1: '+str(path)+'\nCuerpos: '+str(result['bodies'])+' | Pegatinas: '+str(result['stickers'])+'\nDimensiones X/Y/Z (mm, Y vertical): '+str(result['dimensionsMm'])+'\nTriangulos: '+str(result['triangles'])
            if result['warnings']:msg+='\nAcabados Fusion con textura/color no reproducido exactamente: '+', '.join(result['warnings'][:8])+'\nESKALA aplicara su biblioteca cuando reconozca el material.'
            if files:
                ldh_planos.open_central_draft(path,files,source.id,source.versionNumber,transfer)
                transfer=None  # The local transfer server keeps this directory until it closes.
            elif send:
                eskala_open_draft(path,title)
            else:
                ui.messageBox(msg,'LDHconnect '+VERSION)
        except InterruptedError:pass
        except Exception as exc:ui.messageBox('No se ha completado la exportacion: '+str(exc)+'\n'+traceback.format_exc(),'LDHconnect '+VERSION)
        finally:
            if dlg:
                try:dlg.hide()
                except Exception:pass
            if transfer:
                transfer.cleanup()


# J85 NESTRA: non-modal, multi-document selection and acknowledged local transfer.
_NESTRA_EVENT_ID = 'Roman_LDHconnectV2_NestraEvent'
_nestra_session = None
_nestra_event = None
_NESTRA_URL = 'https://tallermantenimiento.github.io/GESTION-TALLER-V2/modulos/nesting_chapas.html'
_NESTRA_ORIGIN = 'https://tallermantenimiento.github.io'


def nestra_hull(points):
    p = sorted(set(points))
    def cross(a,b,c): return (b[0]-a[0])*(c[1]-a[1])-(b[1]-a[1])*(c[0]-a[0])
    def half(seq):
        h=[]
        for v in seq:
            while len(h)>1 and cross(h[-2],h[-1],v)<=0: h.pop()
            h.append(v)
        return h
    return half(p)[:-1]+half(reversed(p))[:-1]


def nestra_fits(points, width=3000., height=1500.):
    # Support points change only at hull-edge directions/normals. Within
    # each interval both projected extents are sinusoids. Test all roots
    # of each dimension constraint, not an angle sampling grid.
    h=nestra_hull(points)
    if len(h)<3: return False
    end=math.pi/2; angles={0.,end}
    for a,b in zip(h,h[1:]+h[:1]):
        angles.add(math.atan2(b[1]-a[1],b[0]-a[0])%end)
    angles=sorted(angles)
    def ext(t):
        c,s=math.cos(t),math.sin(t)
        x=[p[0]*c+p[1]*s for p in h]; y=[-p[0]*s+p[1]*c for p in h]
        return max(x)-min(x),max(y)-min(y)
    def ok(t):
        w,z=ext(t); return w<=width+1e-7 and z<=height+1e-7 or w<=height+1e-7 and z<=width+1e-7
    def roots(a,b,limit,lo,hi):
        r=math.hypot(a,b)
        if r==0 or limit>r: return []
        phi=math.atan2(b,a); d=math.acos(max(-1.,min(1.,limit/r)))
        return [v for k in (-1,0,1) for v in (phi+d+2*k*math.pi,phi-d+2*k*math.pi) if lo<v<hi]
    for lo,hi in zip(angles,angles[1:]):
        if ok(lo) or ok(hi): return True
        mid=(lo+hi)/2;c,s=math.cos(mid),math.sin(mid)
        u=lambda p:p[0]*c+p[1]*s; v=lambda p:-p[0]*s+p[1]*c
        a,b=max(h,key=u),min(h,key=u); d,e=max(h,key=v),min(h,key=v)
        cuts=[lo,hi]
        for limit in (width,height):
            cuts+=roots(a[0]-b[0],a[1]-b[1],limit,lo,hi)
            cuts+=roots(d[1]-e[1],e[0]-d[0],limit,lo,hi)
        cuts=sorted(cuts)
        if any(ok(t) for t in cuts) or any(ok((a+b)/2) for a,b in zip(cuts,cuts[1:])): return True
    return False


def nestra_dxf(poly):
    lines=['0','SECTION','2','HEADER','9','$ACADVER','1','AC1015','9','$INSUNITS','70','4','0','ENDSEC','0','SECTION','2','ENTITIES','0','LWPOLYLINE','8','NESTRA','90',str(len(poly)),'70','1']
    for x,y in poly: lines.extend(('10',f'{x:.6f}','20',f'{y:.6f}'))
    return '\n'.join(lines+['0','ENDSEC','0','EOF',''])


def nestra_edge_points(edge):
    ev=edge.evaluator
    ok,a,b=ev.getParameterExtents()
    if not ok: raise ValueError('No se pudo leer una arista.')
    ok,pts=ev.getStrokes(a,b,0.001) # internal cm = 0.01 mm
    if not ok or len(pts)<2: raise ValueError('No se pudo discretizar una arista.')
    return list(pts),adsk.core.Line3D.cast(edge.geometry) is None


def nestra_geometry(body, selected_face=None):
    if not body.isSolid: raise ValueError('No es una chapa sólida.')
    label=unicodedata.normalize('NFKD',str(body.name)).encode('ascii','ignore').decode().casefold()
    if re.search(r'(?<![a-z])(?:perfil(?:eria|es)?|tubo[s]?|pletina[s]?|varilla[s]?|angular(?:es)?|barra[s]?|tube[s]?|pipe[s]?|profile[s]?|beam[s]?|ipe|hea|heb|upn)(?![a-z])',label):
        raise ValueError('El cuerpo está identificado como perfilería o material lineal.')
    planes=[(f,adsk.core.Plane.cast(f.geometry)) for f in body.faces]
    planes=[(f,p) for f,p in planes if p]
    if len(planes)<2: raise ValueError('Chapa no plana o sin dos caras planas.')
    largest,largest_plane=max(planes,key=lambda fp:fp[0].area)
    face,plane=largest,largest_plane
    if selected_face is not None:
        clicked=adsk.core.Plane.cast(selected_face.geometry)
        # Allow either broad face, even when bevels/notches make areas unequal.
        if not clicked or abs(abs(clicked.normal.dotProduct(largest_plane.normal))-1)>1e-7 or selected_face.area<largest.area*0.80:
            raise ValueError('Pulsa una cara principal de la chapa, no el canto.')
        face,plane=selected_face,clicked
    if face.loops.count!=1: raise ValueError('Tiene agujeros o contornos interiores; NESTRA no los admite en este envío.')
    n=plane.normal; n.normalize(); o=face.pointOnFace
    axis=adsk.core.Vector3D.create(1,0,0) if abs(n.x)<0.8 else adsk.core.Vector3D.create(0,1,0)
    x=axis.crossProduct(n); x.normalize(); y=n.crossProduct(x); y.normalize()
    def project(p):
        v=o.vectorTo(p); return (10*v.dotProduct(x),10*v.dotProduct(y),10*v.dotProduct(n))
    def contour(f):
        if f.loops.count!=1: raise ValueError('Contorno interior no compatible.')
        loop=f.loops.item(0); segments=[]; curved=False
        for co in loop.coEdges:
            pts,c=nestra_edge_points(co.edge); curved|=c
            segments.append([project(p) for p in pts])
        if not segments: raise ValueError('Cara sin contorno.')
        # Join by endpoints; tolerate reversed evaluator directions.
        pts=segments.pop(0)
        while segments:
            matches=[]
            for i,seg in enumerate(segments):
                for reverse in (False,True):
                    if math.dist(pts[-1],seg[-1 if reverse else 0])<0.002: matches.append((i,reverse))
            if not matches: raise ValueError('Contorno no cerrado.')
            i,rev=matches[0]; seg=segments.pop(i)
            if rev: seg.reverse()
            pts.extend(seg[1:])
        if math.dist(pts[0],pts[-1])>=0.002: raise ValueError('Contorno no cerrado.')
        result=[]
        for p in pts[:-1]:
            if not result or math.dist(p,result[-1])>1e-5: result.append(p)
        if len(result)>1 and math.dist(result[0],result[-1])<1e-5:result.pop()
        if not 3<=len(result)<=1000: raise ValueError('Contorno fuera del límite de 3 a 1000 puntos.')
        return result,curved
    top,curves=contour(face)
    if max(abs(p[2]) for p in top)>0.002: raise ValueError('Cara no plana.')
    allpts=[]
    for e in body.edges:
        pts,_=nestra_edge_points(e); allpts.extend(project(p) for p in pts)
    zmin=min(p[2] for p in allpts); zmax=max(p[2] for p in allpts); thickness=zmax-zmin
    if thickness<0.1-1e-6 or min(abs(zmin),abs(zmax))>0.002: raise ValueError('No se pudo verificar el espesor constante.')
    other=zmin if abs(zmax)<abs(zmin) else zmax
    opposite=[f for f,p in planes if f!=face and abs(abs(p.normal.dotProduct(n))-1)<1e-7 and abs(project(f.pointOnFace)[2]-other)<0.002 and f.area>=largest.area*0.80]
    if not opposite: raise ValueError('No se detecta otra cara principal paralela: no parece una chapa plana.')
    opposite_face=max(opposite,key=lambda f:f.area)
    if opposite_face.loops.count!=1: raise ValueError('Tiene contornos interiores; NESTRA no los admite en este envio.')
    # The clicked face is the actual manufacturing outline to export. The
    # opposite face need not have an identical contour; bevels and slight
    # differences are permitted. Still reject hollow/complex solids that do
    # not have the approximate volume of a plate of the measured thickness.
    poly=[p[:2] for p in top]
    expected=face.area*100*thickness
    expected_other=opposite_face.area*100*thickness
    volume=body.volume*1000
    if not (0.90*min(expected,expected_other)-0.1 <= volume <= 1.10*max(expected,expected_other)+0.1):
        raise ValueError('No parece una chapa maciza plana: volumen incompatible con sus caras y espesor.')
    # Check the selected contour itself for self-intersection before DXF.
    def orient(a,b,c):return (b[0]-a[0])*(c[1]-a[1])-(b[1]-a[1])*(c[0]-a[0])
    def on(a,b,c):
        return abs(orient(a,b,c))<=1e-8 and min(a[0],b[0])-1e-7<=c[0]<=max(a[0],b[0])+1e-7 and min(a[1],b[1])-1e-7<=c[1]<=max(a[1],b[1])+1e-7
    def intersects(a,b,c,d):
        p,q,r,t=orient(a,b,c),orient(a,b,d),orient(c,d,a),orient(c,d,b)
        return (p*q<0 and r*t<0) or on(a,b,c) or on(a,b,d) or on(c,d,a) or on(c,d,b)
    count=len(poly)
    for i in range(count):
        for j in range(i+2,count):
            if i==0 and j==count-1:continue
            if intersects(poly[i],poly[(i+1)%count],poly[j],poly[(j+1)%count]):
                raise ValueError('El contorno seleccionado se cruza consigo mismo.')
    w=max(p[0] for p in poly)-min(p[0] for p in poly);h=max(p[1] for p in poly)-min(p[1] for p in poly)
    # The sampled hull is a subset of the true curved outline. A negative
    # result proves no fit; a near-boundary positive result needs caution.
    fits=nestra_fits(poly)
    uncertain=curves and fits and not nestra_fits(poly,2999.98,1499.98)
    hull=nestra_hull(poly)
    if len(hull)<3:raise ValueError('Contorno sin superficie.')
    min_span=min((max((p[0]-a[0])*-(b[1]-a[1])+(p[1]-a[1])*(b[0]-a[0]) for p in hull)-min((p[0]-a[0])*-(b[1]-a[1])+(p[1]-a[1])*(b[0]-a[0]) for p in hull))/math.dist(a,b) for a,b in zip(hull,hull[1:]+hull[:1]))
    if thickness*5>min_span+1e-6: raise ValueError('No parece una chapa plana: anchura insuficiente respecto al espesor.')
    ox=min(p[0] for p in poly);oy=min(p[1] for p in poly)
    dxf=nestra_dxf([(a-ox,b-oy) for a,b in poly])
    if len(dxf)>100000: raise ValueError('DXF demasiado grande.')
    return dict(dxf=dxf,thickness=round(thickness,5),material=str(body.material.name if body.material else '')[:150],curves=curves,fits=fits,uncertain=uncertain,size=f'{w:.1f} × {h:.1f} mm')


_NESTRA_HTML='<!doctype html><html lang="es"><head><meta charset="utf-8"><style>\n*{box-sizing:border-box}html,body{height:100%;margin:0}body{font:13px Arial,sans-serif;background:#172333;color:#e8edf2;overflow:hidden}#app{height:100%;display:flex;flex-direction:column;padding:12px;gap:8px}header{flex:none}h2{font-size:14px;letter-spacing:1px;color:#edb958;margin:0 0 7px}.stats{display:flex;align-items:baseline;gap:12px}#count{font-size:27px;font-weight:700;color:#fff}#summary{color:#c1cbd6;line-height:1.5}#mode{color:#9be0bc;font-size:12px;font-weight:bold;margin:5px 0}#stock{color:#c4cbd3;font-size:12px;overflow-wrap:anywhere}p{line-height:1.4;margin:5px 0;color:#d4dde6}.tools{display:flex;gap:5px}button{font:inherit;padding:7px 9px;background:#304257;color:#fff;border:1px solid #53667c;border-radius:4px;cursor:pointer}button:disabled{opacity:.42;cursor:default}.tools button{flex:1;white-space:nowrap}#status{padding:7px 8px;background:#202e40;border-radius:4px;line-height:1.35;overflow-wrap:anywhere;max-height:68px;overflow:auto;flex:none}#list{flex:1;min-height:0;overflow:auto;padding-right:4px}.group{font-size:11px;color:#c5d0dc;margin:9px 0 5px;text-transform:uppercase;letter-spacing:.5px}.item{display:flex;align-items:center;gap:8px;background:#243549;border-left:3px solid #8cc9a9;margin:4px 0;padding:8px;border-radius:4px}.item div{min-width:0;flex:1;overflow-wrap:anywhere}.item b{font-size:13px}small{display:block;color:#bbc8d5;margin-top:3px;font-size:11px}.item.bad{border-color:#ff7373}.item.bad small{color:#ff9292}.item.warn{border-color:#efbd62}.item.warn small{color:#efbd62}.remove{font-size:12px;padding:5px 7px;flex:none}.empty{color:#9daec0;padding:16px 5px;text-align:center}.foot{flex:none;border-top:1px solid #435267;padding-top:8px}#reason{color:#edbd6c;font-size:12px;line-height:1.35;margin-bottom:6px;overflow-wrap:anywhere}#send{background:#e5aa43;color:#172333;width:100%;font-weight:700;font-size:14px;padding:11px}#send:disabled{background:#394657;color:#b5c0cc;opacity:1}#connection{color:#f6cb70;font-size:12px}\n</style></head><body><main id="app"><header><h2>NESTRA · LOTE DE CHAPAS</h2><div class="stats"><span id="count">0 chapas</span><span id="summary">0 diseños</span></div><div id="mode">Conectando…</div><div id="stock"></div><p>Pulsa las caras principales de las chapas. Cambia de diseño sin cerrar el panel.</p><div id="connection">Conectando con Fusion…</div></header><div class="tools"><button id="pause" disabled>Pausar</button><button id="refresh" disabled>Revisar</button><button id="clear" disabled>Vaciar</button></div><div id="status" role="status">Selecciona chapas para comenzar.</div><section id="list"></section><footer class="foot"><div id="reason">Selecciona al menos una chapa.</div><button id="send" disabled>ENVIAR A NESTRA</button></footer></main>\n<script>\nvar $=function(id){return document.getElementById(id);};var ready=false;\nfunction send(a,d){try{if(typeof adsk===\'undefined\'||typeof adsk.fusionSendData!==\'function\')return false;adsk.fusionSendData(a,JSON.stringify(d===undefined?\'\':d));return true;}catch(e){$(\'connection\').textContent=\'Sin conexión con Fusion: \'+e.message;return false;}}\nwindow.fusionJavaScriptHandler={handle:function(a,t){if(a!==\'state\')return \'ignored\';try{var s=JSON.parse(t);ready=true;$(\'connection\').textContent=\'\';$(\'count\').textContent=s.rows.length+\' chapas\';$(\'summary\').textContent=s.designCount+\' diseños · \'+s.validCount+\' válidas\'+(s.issueCount?\' · \'+s.issueCount+\' incidencias\':\'\');$(\'mode\').textContent=s.busy?\'Enviando…\':s.paused?\'Selección pausada\':\'● Selección activa\';$(\'stock\').textContent=s.stock||\'\';$(\'status\').textContent=s.message;$(\'reason\').textContent=s.busy?\'Esperando confirmación del navegador.\':s.reason||\'Lote listo para enviar.\';$(\'reason\').style.color=s.canSend?\'#9be0bc\':\'#edbd6c\';$(\'pause\').textContent=s.paused?\'Reanudar\':\'Pausar\';$(\'send\').disabled=!s.canSend;$(\'send\').textContent=s.busy?\'ENVIANDO…\':\'ENVIAR \'+(s.rows.length?s.rows.length+\' CHAPAS\':\'\')+\' A NESTRA\';$(\'clear\').disabled=s.busy||!s.rows.length;$(\'refresh\').disabled=s.busy||!s.rows.length;$(\'pause\').disabled=s.busy;var list=$(\'list\'),old=list.scrollTop;while(list.firstChild)list.removeChild(list.firstChild);var groups={};s.rows.forEach(function(r){if(!groups[r.group])groups[r.group]=[];groups[r.group].push(r);});Object.keys(groups).forEach(function(key){var rows=groups[key],head=document.createElement(\'div\');head.className=\'group\';head.textContent=\'Diseño \'+key+\' · \'+rows[0].design+\' · \'+rows.length+\' ud.\';list.appendChild(head);rows.forEach(function(r){var li=document.createElement(\'div\');li.className=\'item\'+(r.bad?\' bad\':r.warning?\' warn\':\'\');var text=document.createElement(\'div\'),title=document.createElement(\'b\'),detail=document.createElement(\'small\');title.textContent=r.name;detail.textContent=r.detail;text.appendChild(title);text.appendChild(detail);var btn=document.createElement(\'button\');btn.className=\'remove\';btn.textContent=\'Quitar\';btn.disabled=s.busy;btn.onclick=function(){send(\'remove\',r.id);};li.appendChild(text);li.appendChild(btn);list.appendChild(li);});});if(!s.rows.length){var empty=document.createElement(\'div\');empty.className=\'empty\';empty.textContent=\'Todavía no hay chapas seleccionadas.\';list.appendChild(empty);}list.scrollTop=old;return \'ok\';}catch(e){$(\'connection\').textContent=\'Error de panel: \'+e.message;return \'error\';}}};\n[\'pause\',\'refresh\',\'clear\',\'send\'].forEach(function(a){$(a).onclick=function(){send(a);};});function hello(){if(!ready){send(\'ready\');setTimeout(hello,500);}}hello();\n</script></body></html>'

class NestraSession:
    def __init__(self,app):
        self.app=app;self.ui=app.userInterface;self.rows=[];self.events=[];self.palette=None;self.temp=None;self.ready=False;self.paused=False;self.busy=False;self.guard=False;self.message='Selecciona chapas de uno o varios diseños.';self.server=None;self.timer=None;self.requested=False;self.pending=[];self.selection_pending=False;self.inline_failed=False
        self.install(self.ui.activeSelectionChanged,NestraSelection(self))
        self.install(self.app.documentActivated,NestraActivated(self))
        self.install(self.app.documentDeactivating,NestraSaving(self))
        self.install(self.app.documentClosing,NestraSaving(self))
        self.install(self.app.documentSaving,NestraSaving(self))
        self.install(self.app.documentSaved,NestraSaved(self))
    def install(self,event,handler): event.add(handler);self.events.append((event,handler))
    def queue(self,action,**kw): self.app.fireCustomEvent(_NESTRA_EVENT_ID,json.dumps(dict(action=action,**kw)))
    def show(self):
        # The default Select command must be running, not a command dialog.
        self.requested=True;self.paused=False
        try:
            if not self.palette or not self.palette.isValid:
                for pid in ('Roman_LDHconnect_NestraPalette_J86','Roman_LDHconnect_NestraPalette_J87','Roman_LDHconnect_NestraPalette_J88','Roman_LDHconnect_NestraPalette_J89'):
                    stale=self.ui.palettes.itemById(pid)
                    if stale and stale.isValid:stale.deleteMe()
                self.ready=False
                if self.temp:self.temp.cleanup()
                self.temp=tempfile.TemporaryDirectory(prefix='LDH_NESTRA_UI_')
                path=Path(self.temp.name)/'nestra.html'
                path.write_text(_NESTRA_HTML,encoding='utf-8')
                # Same file URI and browser configuration as the Planos palette.
                self.palette=self.ui.palettes.add('Roman_LDHconnect_NestraPalette_J89','NESTRA - Seleccion de chapas',path.resolve().as_uri(),False,True,True,420,590,True)
                if not self.palette:raise RuntimeError('Fusion no pudo crear la paleta.')
                self.install(self.palette.incomingFromHTML,NestraHTML(self))
                self.install(self.palette.closed,NestraClosed(self))
            try:
                self.palette.dockingState=adsk.core.PaletteDockingStates.PaletteDockStateRight
            except Exception as exc:self.app.log('NESTRA acoplamiento: '+str(exc))
            self.palette.isVisible=True
            if not self.palette.isVisible:raise RuntimeError('Fusion no ha mostrado la paleta.')
        except Exception as exc:
            self.app.log('NESTRA paleta: '+traceback.format_exc())
            self.close();self.message='Panel no disponible. El lote se conserva; pulsa NESTRA para reabrirlo.'
            self.ui.messageBox('No se pudo mostrar el panel lateral: '+str(exc)+'\n\nEl lote se conserva. Pulsa NESTRA para reabrirlo.','NESTRA')
        for r in self.rows:
            if r['doc']==self.app.activeDocument:self.recheck(r)
        self.update()
        self.refresh_view()
    def restore(self,r):
        g=r.pop('graphics',None)
        if g:
            try:
                if g.isValid:g.deleteMe()
            except Exception:pass
        if 'opacity' in r:
            try:
                if r['body'].isValid:r['body'].opacity=r['opacity']
                r.pop('opacity',None)
            except Exception as exc:self.app.log('NESTRA restaurar opacidad: '+str(exc))
    def mark(self,r):
        self.restore(r)
        b=r['body']
        try:
            r['opacity']=b.opacity
            b.opacity=0.12
            if r.get('geometry') and not r['geometry']['fits']:
                group=r['design_obj'].rootComponent.customGraphicsGroups.add();r['graphics']=group;group.isSelectable=False
                graphic=group.addBRepBody(adsk.fusion.TemporaryBRepManager.get().copy(b));graphic.color=adsk.fusion.CustomGraphicsSolidColorEffect.create(adsk.core.Color.create(230,40,40,255));graphic.setOpacity(0.85,True);graphic.isSelectable=False;graphic.depthPriority=2
        except Exception as exc:self.app.log('NESTRA marca visual: '+str(exc))
    def refresh_view(self):
        try:self.app.activeViewport.refresh()
        except Exception:pass
    def recheck(self,r):
        self.restore(r);r['error']=''
        try:
            if not r['doc'].isValid or not r['body'].isValid:raise ValueError('Cuerpo no disponible: abre su diseño y vuelve a seleccionarlo.')
            
            face=r.get('face')
            if face is None or not face.isValid:raise ValueError('La cara seleccionada ha cambiado. Quita la chapa y selecciona de nuevo su cara principal.')
            r['geometry']=nestra_geometry(r['body'],face);r['name']=str(r['body'].name)[:150] or 'Chapa';r['design']=str(r['doc'].name)[:150] or 'Diseño'
        except Exception as exc:r['error']=str(exc);r['geometry']=None
        if not self.paused and r['doc']==self.app.activeDocument and r.get('geometry'):self.mark(r)
    def capture(self):
        # The default Fusion selector remains non-modal across document tabs.
        # Only broad BRep faces enter NESTRA; edges, vertices and other entities
        # are ignored and deselected on the deferred event, never added to rows.
        if self.guard or self.busy or self.paused or not self.requested:return
        if self.ui.activeCommand not in ('','SelectCommand'):return
        design=adsk.fusion.Design.cast(self.app.activeProduct);doc=self.app.activeDocument
        if not design or not doc:return
        sels=self.ui.activeSelections
        if not sels.count:return
        for i in range(sels.count):
            e=sels.item(i).entity;f=adsk.fusion.BRepFace.cast(e)
            b=f.body if f else None
            if not any(d==doc and old==b and prior==f for d,_,old,prior in self.pending):
                self.pending.append((doc,design,b,f))
        if not self.selection_pending:
            self.selection_pending=True;self.queue('selection')
    def select(self):
        self.selection_pending=False;pending,self.pending=self.pending,[]
        if self.guard or self.busy or self.paused or not self.requested:return
        if self.ui.activeCommand not in ('','SelectCommand'):return
        self.guard=True
        try:
            if any(doc==self.app.activeDocument for doc,_,_,_ in pending):
                try:self.ui.activeSelections.clear()
                except Exception:pass
            for doc,design,b,f in pending:
                if b is None or f is None:
                    self.message='Selección ignorada. Pulsa la cara principal de una chapa.';continue
                if not b.isValid or not f.isValid:continue
                if any(r['doc']==doc and r['body']==b for r in self.rows):
                    self.message='Chapa ya seleccionada. Usa Quitar para retirarla.';continue
                if len(self.rows)>=128:self.message='Máximo 128 chapas por lote.';break
                name=str(b.name)[:150] or 'Chapa'
                try:g=nestra_geometry(b,f)
                except Exception as exc:
                    self.message='No añadida: '+name+' · '+str(exc);continue
                # The receiver has one stock specification for the entire batch.
                first=next((r['geometry'] for r in self.rows if r.get('geometry')),None)
                if first and (abs(first['thickness']-g['thickness'])>0.001 or first['material'].strip().casefold()!=g['material'].strip().casefold()):
                    self.message='No añadida: '+name+' · material o espesor distinto del lote. Envíala en otro lote.';continue
                r=dict(id=uuid.uuid4().hex,doc=doc,design_obj=design,body=b,face=f,name=name,design=str(doc.name)[:150] or 'Diseño',geometry=g,error='')
                self.rows.append(r)
                if doc==self.app.activeDocument:self.mark(r)
                self.message=('No cabe en 3000 × 1500: '+name if not g['fits'] else 'Verifica el límite dimensional de '+name if g['uncertain'] else 'Chapa añadida: '+name)
            self.update();self.refresh_view()
        finally:self.guard=False
    def block_reason(self):
        if not self.rows:return 'Selecciona al menos una chapa.'
        if any(r.get('error') or not r.get('geometry') for r in self.rows):return 'Hay chapas modificadas o no disponibles. Revisa las incidencias o quítalas.'
        if any(not r['geometry']['fits'] for r in self.rows):return 'Hay chapas que no caben en 3000 × 1500 mm. Corrígelas o quítalas.'
        if any(r['geometry']['uncertain'] for r in self.rows):return 'Hay un contorno curvo en el límite dimensional. Revísalo antes de enviar.'
        g=[r['geometry'] for r in self.rows]
        if max(x['thickness'] for x in g)-min(x['thickness'] for x in g)>0.001 or len({x['material'].strip().casefold() for x in g})!=1:return 'El lote debe compartir material y espesor.'
        return ''
    def compatible(self):return not self.block_reason()
    def update(self):
        if not self.palette or not self.palette.isValid:return
        try:self.palette.name=f'NESTRA · {len(self.rows)} chapas'
        except Exception:pass
        if not self.ready:return
        rows=[]
        docs=[]
        for r in self.rows:
            if not any(r['doc']==d for d in docs):docs.append(r['doc'])
            g=r.get('geometry');error=r.get('error','');bad=bool(g and not g['fits']);warn=bool(error or g and g['uncertain']); detail=error or (g['size']+' · '+str(g['thickness'])+' mm'+(' · NO CABE' if bad else ' · Verificar límite' if warn else ' · Cabe'))
            rows.append(dict(id=r['id'],name=r['name'],design=r['design'],group=next(i+1 for i,d in enumerate(docs) if d==r['doc']),bad=bad,warning=warn,detail=detail))
        issue_count=sum(bool(r['bad'] or r['warning']) for r in rows)
        first=next((r['geometry'] for r in self.rows if r.get('geometry')),None)
        stock=(str(first['thickness'])+' mm · '+(first['material'] or 'Material sin identificar')) if first else ''
        reason=self.block_reason()
        try:
            self.palette.sendInfoToHTML('state',json.dumps(dict(rows=rows,designCount=len(docs),validCount=len(rows)-issue_count,issueCount=issue_count,paused=self.paused,busy=self.busy,canSend=not reason and not self.busy,reason=reason,stock=stock,message=self.message),ensure_ascii=False))
        except Exception as exc:self.app.log('NESTRA comunicacion HTML: '+str(exc))
    def clear(self):
        for r in self.rows:self.restore(r)
        self.rows.clear();self.refresh_view()
    def close(self):
        self.paused=True;self.requested=False;self.pending.clear();self.selection_pending=False
        for r in self.rows:self.restore(r)
        self.refresh_view()
    def stop(self):
        self.clear()
        if self.server:self.end_transfer()
        for e,h in reversed(self.events):
            try:e.remove(h)
            except Exception:pass
        self.events.clear()
        if self.palette and self.palette.isValid:self.palette.deleteMe()
        if self.temp:self.temp.cleanup()
    def end_transfer(self):
        timer,self.timer=self.timer,None
        if timer:timer.cancel()
        server,self.server=self.server,None
        if server:server.shutdown();server.server_close()
        self.busy=False
    def send(self):
        for r in self.rows:self.recheck(r)
        if not self.compatible():self.message=self.block_reason();self.update();return
        g=self.rows[0]['geometry']; payload=dict(schema='ldh-nestra-1',thicknessMm=g['thickness'],material=g['material'],curves=any(r['geometry']['curves'] for r in self.rows),pieces=[dict(id=r['id'],name=r['name'],design=r['design'],dxf=r['geometry']['dxf']) for r in self.rows]); raw=json.dumps(payload,ensure_ascii=False).encode('utf-8')
        if len(raw)>8*1024*1024:raise ValueError('El lote supera 8 MB. Divide el envío.')
        from http.server import BaseHTTPRequestHandler,ThreadingHTTPServer
        from threading import Thread,Timer
        from urllib.parse import urlencode
        nonce=uuid.uuid4().hex; session=self; prefix='/'+nonce+'/'
        class Receiver(BaseHTTPRequestHandler):
            def log_message(self,*a):pass
            def valid(self):return self.headers.get('Origin')==_NESTRA_ORIGIN and self.headers.get('Host')==f'127.0.0.1:{self.server.server_port}' and self.path in (prefix+'batch',prefix+'received')
            def reply(self,status,data=b''):
                self.send_response(status);self.send_header('Access-Control-Allow-Origin',_NESTRA_ORIGIN);self.send_header('Access-Control-Allow-Methods','GET, POST, OPTIONS');self.send_header('Access-Control-Allow-Private-Network','true');self.send_header('Cache-Control','no-store');self.send_header('Vary','Origin');self.send_header('Content-Type','application/json');self.send_header('Content-Length',str(len(data)));self.end_headers()
                if data:self.wfile.write(data)
            def do_OPTIONS(self):self.reply(204) if self.valid() else self.send_error(403)
            def do_GET(self):self.reply(200,raw) if self.valid() and self.path==prefix+'batch' else self.send_error(403)
            def do_POST(self):
                if not self.valid() or self.path!=prefix+'received':self.send_error(403);return
                self.reply(204);session.queue('received',nonce=nonce)
        self.server=ThreadingHTTPServer(('127.0.0.1',0),Receiver);self.nonce=nonce; self.busy=True
        Thread(target=self.server.serve_forever,daemon=True).start();self.timer=Timer(600,lambda:session.queue('timeout',nonce=nonce));self.timer.daemon=True;self.timer.start()
        try:
            if not webbrowser.open(_NESTRA_URL+'?ldh_nestra=1#'+urlencode(dict(lote=nonce,puerto=self.server.server_port)),new=2):raise RuntimeError('No se pudo abrir NESTRA.')
        except Exception:self.end_transfer();raise
        self.message='Esperando confirmación de NESTRA. Permite el acceso local si el navegador lo solicita.';self.update()
    def action(self,a,d):
        if a=='show':self.show();return
        if a=='selection':self.select();return
        if a=='ready':self.ready=True
        elif a=='received' and self.busy and d.get('nonce')==self.nonce:self.end_transfer();self.clear();self.message='Lote recibido y guardado como borrador en NESTRA.'
        elif a=='timeout' and self.busy and d.get('nonce')==self.nonce:self.end_transfer();self.message='No se confirmó la recepción. El lote se conserva; reintenta.'
        elif a=='closed':self.close()
        elif self.busy:return
        elif a=='resume':
            self.requested=True;self.paused=False
            for r in self.rows:
                if r['doc']==self.app.activeDocument:self.recheck(r)
        elif a=='pause':
            self.paused=not self.paused
            for r in self.rows:
                if self.paused:self.restore(r)
                elif r['doc']==self.app.activeDocument:self.recheck(r)
        elif a=='refresh':
            for r in self.rows:self.recheck(r)
        elif a=='remove':
            for r in list(self.rows):
                if r['id']==d.get('value'):self.restore(r);self.rows.remove(r)
        elif a=='clear':
            if self.ui.messageBox('¿Vaciar todas las chapas seleccionadas?','NESTRA',adsk.core.MessageBoxButtonTypes.YesNoButtonType)==adsk.core.DialogResults.DialogYes:self.clear()
        elif a=='saved':
            if not self.paused and self.requested and self.palette and self.palette.isValid:
                for r in self.rows:
                    if r['doc']==self.app.activeDocument:self.recheck(r)
        elif a=='activated':
            if self.requested and self.palette and self.palette.isValid:
                self.palette.isVisible=True
            if not self.paused and self.requested:
                for r in self.rows:
                    if r['doc']==self.app.activeDocument:self.recheck(r)
                    else:self.restore(r)
        elif a=='send':self.send()
        self.update();self.refresh_view()


class NestraSelection(adsk.core.ActiveSelectionEventHandler):
    def __init__(self,s):super().__init__();self.s=s
    def notify(self,args):
        try:self.s.capture()
        except Exception as exc:self.s.message=str(exc);self.s.update();self.s.app.log('NESTRA selección: '+traceback.format_exc())
class NestraActivated(adsk.core.DocumentEventHandler):
    def __init__(self,s):super().__init__();self.s=s
    def notify(self,args):self.s.queue('activated')
class NestraSaving(adsk.core.DocumentEventHandler):
    def __init__(self,s):super().__init__();self.s=s
    def notify(self,args):
        for r in self.s.rows:
            if r['doc']==args.document:self.s.restore(r)
class NestraSaved(adsk.core.DocumentEventHandler):
    def __init__(self,s):super().__init__();self.s=s
    def notify(self,args):self.s.queue('saved')
class NestraHTML(adsk.core.HTMLEventHandler):
    def __init__(self,s):super().__init__();self.s=s
    def notify(self,args):
        if args.action in ('ready','pause','refresh','remove','clear','send'):self.s.queue(args.action,value=json.loads(args.data or '""'))
class NestraClosed(adsk.core.UserInterfaceGeneralEventHandler):
    def __init__(self,s):super().__init__();self.s=s
    def notify(self,args):self.s.queue('closed')
class NestraLaunch(adsk.core.CustomEventHandler):
    def __init__(self,s):super().__init__();self.s=s
    def notify(self,args):
        d={}
        try:
            d=json.loads(args.additionalInfo or '{}');self.s.action(d.get('action','show'),d)
        except Exception as exc:
            self.s.message=str(exc);self.s.update();self.s.app.log('NESTRA: '+traceback.format_exc())
            if d.get('action')=='show' or not self.s.palette or not self.s.palette.isValid:self.s.ui.messageBox(str(exc),'NESTRA')


class NestraOpenExecute(adsk.core.CommandEventHandler):
    def __init__(self,session):super().__init__();self.session=session
    def notify(self,args):self.session.queue('show')

class Created(adsk.core.CommandCreatedEventHandler):
    def __init__(self, key, label):
        super().__init__()
        self.key = key
        self.label = label

    def notify(self, args):
        try:
            command = args.command
            inputs = command.commandInputs
            app = adsk.core.Application.get()
            doc = app.activeDocument
            name = doc.name if doc else 'Sin documento'
            message = 'LDHconnect ' + VERSION + '\nDiseño activo: ' + name
            if self.key=='Nestra':
                if not _nestra_session: raise RuntimeError('NESTRA no está disponible.')
                handler=NestraOpenExecute(_nestra_session)
                command.execute.add(handler);_handlers.append(handler)
                return
            if self.key=='Planos':
                app.fireCustomEvent(_PLANOS_EVENT_ID)
                return
            if self.key=='Eskala':
                design=adsk.fusion.Design.cast(app.activeProduct)
                if not design or not doc:raise ValueError('Abre un diseno 3D.')
                command.okButtonText='Exportar';command.cancelButtonText='Cerrar';command.isExecutedWhenPreEmpted=False
                mode=inputs.addDropDownCommandInput('eskala_mode','Destino',adsk.core.DropDownStyles.TextListDropDownStyle)
                mode.listItems.add('Guardar GLB',False,'');mode.listItems.add('Enviar a ESKALA',True,'')
                title=inputs.addStringValueInput('eskala_title','Nombre',name)
                try:
                    count=len(ldh_planos.linked_plan_files(doc))
                    plans_help=f'Planos vinculados: {count}. Se adjuntan al elegir Enviar a ESKALA.'
                except (KeyError, ValueError, OSError):
                    plans_help='No se pudo leer la lista de planos vinculados. Revísala en Planos antes de enviar.'
                inputs.addTextBoxCommandInput(
                    'eskala_help','','Escala 1:1, cuerpos visibles, colores y pegatinas integradas. '
                    'Revisa el envío y guarda el diseño en ESKALA.\n'+plans_help,5,True
                )
                handler=EskalaExportExecute(app,design,doc,mode,title);command.execute.add(handler);_handlers.append(handler);return
            if self.key in ('Stickers','StickerEdit'):
                global _sticker_menu_target,_sticker_resume
                target=None;resume=None
                if self.key=='Stickers' and _sticker_resume is not None:
                    saved=_sticker_resume;_sticker_resume=None
                    if saved[0]==doc:resume=saved[1]
                if self.key=='StickerEdit':
                    saved=_sticker_menu_target;_sticker_menu_target=None
                    if saved and saved[0]==doc:target=sticker_native_entity(saved[1])
                    if target is None:raise ValueError('Vuelve a seleccionar la pegatina y abre su menu contextual.')
                elif resume is None:
                    # If Fusion retains the active selection at command creation,
                    # the existing PEGATINAS button can open that decal directly.
                    selections=app.userInterface.activeSelections
                    if selections.count==1:target=sticker_native_entity(selections.item(0).entity)
                session=StickerSession(command,app)
                changed=StickerChanged(session);validate=StickerValidate(session);execute=StickerExecute(session);preview=StickerPreview(session)
                command.inputChanged.add(changed);command.validateInputs.add(validate);command.execute.add(execute);command.executePreview.add(preview)
                hover=StickerHover(session);leave=StickerHover(session,True);select=StickerSelect(session);deactivate=StickerClose(session);destroy=StickerClose(session,True)
                command.preSelectMouseMove.add(hover);command.preSelectStart.add(hover);command.preSelectEnd.add(leave);command.select.add(select)
                command.deactivate.add(deactivate);command.destroy.add(destroy)
                _handlers.extend((changed,validate,execute,preview,hover,leave,select,deactivate,destroy))
                if resume is not None:
                    resume_handler=StickerResumeMode(session,resume);command.activate.add(resume_handler);_handlers.append(resume_handler)
                elif target is not None:
                    open_edit=StickerOpenEdit(session,target);command.activate.add(open_edit);_handlers.append(open_edit)
                return
            if self.key in ('SawOrganize','SawModels'):
                design=adsk.fusion.Design.cast(app.activeProduct)
                if design is None or doc is None: raise ValueError('Abre un diseno 3D.')
                command.okButtonText='Organizar'; command.cancelButtonText='Cancelar'; command.isExecutedWhenPreEmpted=False
                models=self.key=='SawModels'
                help_text=('Agrupa los cuerpos con procedencia SIERRA verificada por su modelo original. Respeta las carpetas ajenas. No corta, no elimina ni modifica las piezas.' if models else 'Agrupa exclusivamente superficies ocultas de SIERRA. No corta, no elimina y no modifica las piezas.')
                inputs.addTextBoxCommandInput('saw_organize_help','',help_text,4,True)
                handler=SawOrganizeExecute(app,doc,design,models); command.execute.add(handler); _handlers.append(handler)
                return
            if self.key == 'Knife':
                open_started=time.perf_counter()
                if _nestra_session and _nestra_session.requested:
                    _nestra_session.paused=True
                    _nestra_session.pending.clear(); _nestra_session.selection_pending=False
                    for row in _nestra_session.rows: _nestra_session.restore(row)
                    _nestra_session.message='Seleccion pausada por SIERRA. El lote se conserva; pulsa Reanudar en NESTRA.'
                    _nestra_session.update()
                session=SawBatch(command,app)
                saw_clean_view(app,session.root,session.events)
                activate=SawActivate(session); command.activate.add(activate); _handlers.append(activate)
                # J61: opening is non-destructive and never scans/recolors
                # the document. Full verification remains after real cuts
                # and is available on demand before any marks.
                changed=KnifeChanged(session); destroy=SawDestroy(session); preview=KnifePreview(session)
                execute=SawExecute(session); validate=SawValidate(session)
                command.inputChanged.add(changed); command.destroy.add(destroy); command.executePreview.add(preview)
                command.execute.add(execute); command.validateInputs.add(validate)
                _handlers.extend((changed,destroy,preview,execute,validate))
                picker=SawThroughPicker(session); session.through_picker=picker
                try: picker.attach()
                except Exception as exc:
                    picker.log('activar',exc); picker.close()
                    session.say('Seleccion nativa disponible; seleccion oculta no disponible en esta version de Fusion.')
                session.aux_state['open_setup_seconds']=round(time.perf_counter()-open_started,3)
                session.events.append('Apertura SIERRA (preparacion Python): %.3f s'%session.aux_state['open_setup_seconds'])
                return
            if self.key == 'Despiece':
                review=None
                try:
                    review=Review(command,app)
                    validate=ValidateReview(review); execute=ExecuteReview(review)
                    changed=ReviewChanged(review)
                    command.validateInputs.add(validate); command.execute.add(execute); command.inputChanged.add(changed)
                    destroy=DestroyReview(review); command.destroy.add(destroy)
                    _handlers.extend((validate,execute,changed,destroy))
                    return
                except Exception as exc:
                    for pending in list(_review_sessions):
                        if pending.command==command: pending.close_graphics()
                    message+='\nNo se ha podido preparar la revision: '+diagnostic_error(exc)
                    inputs.addBoolValueInput('export_failed_diag','Exportar informe de pruebas',False,'',False)
                    handler=FailedDiagnostic(app,message); command.inputChanged.add(handler); _handlers.append(handler)
            elif self.key == 'Config':
                message += '\nCatalogo LDH: consulta desde Despiece. Solo cuerpos visibles. Envio para revisar en Configuracion o exportacion JSON.'
            else:
                message += '\n' + self.label + ': funcion pendiente de integracion. No se enviaran datos.'
            inputs.addTextBoxCommandInput('ldh_status', 'Estado', message, 22 if self.key == 'Despiece' else 5, True)
        except Exception:
            _ui.messageBox(traceback.format_exc(), 'LDHconnect ' + VERSION)

def _cleanup():
    global _planos_session, _planos_event, _nestra_session, _nestra_event
    common_close_pilot()
    sticker_follow_stop()
    for review in list(_review_sessions):
        try: review.close_graphics()
        except Exception as exc: review.app.log('LDH Despiece: detener: '+str(exc))
    review_clear_open_documents(adsk.core.Application.get())
    if _nestra_session:
        _nestra_session.stop()
        _nestra_session=None
    if _nestra_event:
        adsk.core.Application.get().unregisterCustomEvent(_NESTRA_EVENT_ID)
        _nestra_event=None
    if _planos_session:
        _planos_session.stop()
        _planos_session = None
    if _planos_event:
        adsk.core.Application.get().unregisterCustomEvent(_PLANOS_EVENT_ID)
        _planos_event = None
    global _sticker_menu_handler, _sticker_menu_target,_sticker_continue_event,_sticker_continue_queue,_sticker_resume
    _sticker_menu_target=None;_sticker_continue_queue=None;_sticker_resume=None
    if _sticker_continue_event is not None:
        try:adsk.core.Application.get().unregisterCustomEvent(_sticker_continue_id)
        except Exception:pass
    _sticker_continue_event=None
    if _ui and _sticker_menu_handler is not None:
        try:_ui.markingMenuDisplaying.remove(_sticker_menu_handler)
        except Exception:pass
    _sticker_menu_handler=None
    if _ui:
        edit_def=_ui.commandDefinitions.itemById(_STICKER_EDIT_ID)
        if edit_def:edit_def.deleteMe()
    for session in list(_saw_display_sessions):
        try: session.close_display(); session.clear()
        except Exception as exc: session.events.append(diagnostic_error(exc))
    if not _ui:
        return
    ws = _ui.workspaces.itemById(WORKSPACE)
    if ws:
        tab = ws.toolbarTabs.itemById(TAB)
        panel = tab.toolbarPanels.itemById(PANEL) if tab else None
        if not panel: panel = ws.toolbarPanels.itemById(PANEL)
        if panel:
            panel.deleteMe()
        if tab:
            tab.deleteMe()
    for key in [key for key,_,_ in COMMANDS]+['NestraBatch']:
        definition = _ui.commandDefinitions.itemById('Roman_LDHconnectV2_' + key)
        if definition:
            definition.deleteMe()
    _handlers.clear()

def run(context):
    global _ui, _saw_event, _sticker_menu_handler,_sticker_continue_event, _planos_session, _planos_event, _nestra_session, _nestra_event
    _ui = adsk.core.Application.get().userInterface
    try:
        _cleanup()
        app=adsk.core.Application.get()
        try:
            design=adsk.fusion.Design.cast(app.activeProduct)
            if design:
                cleanup_log=[]
                saw_clear_graphics(design.rootComponent,cleanup_log)
                saw_hide_aux_surfaces(design.rootComponent,cleanup_log)
                if cleanup_log: app.log('\n'.join(cleanup_log))
                app.activeViewport.refresh()
        except Exception as exc: app.log('SIERRA limpieza inicial: '+str(exc))
        try: app.unregisterCustomEvent(_saw_reopen_id)
        except Exception: pass
        _saw_event=app.registerCustomEvent(_saw_reopen_id)
        handler=SawContinue(); _saw_event.add(handler); _handlers.append(handler)
        _planos_session = ldh_planos.Planos(app)
        _planos_event = app.registerCustomEvent(_PLANOS_EVENT_ID)
        planos_handler = ldh_planos.PlanosLaunch(_planos_session)
        _planos_event.add(planos_handler)
        _handlers.append(planos_handler)
        try:
            _nestra_event=app.registerCustomEvent(_NESTRA_EVENT_ID)
            _nestra_session=NestraSession(app)
            nestra_handler=NestraLaunch(_nestra_session)
            _nestra_event.add(nestra_handler);_handlers.append(nestra_handler)
        except Exception as exc:
            app.log("LDH NESTRA no disponible: "+str(exc))
        ws = _ui.workspaces.itemById(WORKSPACE)
        if not ws:
            raise RuntimeError('No se encuentra el espacio de trabajo Diseno.')
        tab = ws.toolbarTabs.itemById(TAB) or ws.toolbarTabs.add(TAB, 'LDH V2')
        panel = tab.toolbarPanels.itemById(PANEL)
        if not panel: panel = tab.toolbarPanels.add(PANEL, 'LDHconnectV2 ' + VERSION)
        for key, label, tip in COMMANDS:
            definition = _ui.commandDefinitions.addButtonDefinition('Roman_LDHconnectV2_' + key, label, tip + ' | ' + VERSION, icon_folder('Knife' if key in ('SawOrganize','SawModels') else key))
            handler = Created(key, label)
            definition.commandCreated.add(handler)
            _handlers.append(handler)
            control = panel.controls.addCommand(definition)
            control.isPromotedByDefault = key not in ('SawOrganize','SawModels')
            control.isPromoted = key not in ('SawOrganize','SawModels')
        try:
            try:app.unregisterCustomEvent(_sticker_continue_id)
            except Exception:pass
            _sticker_continue_event=app.registerCustomEvent(_sticker_continue_id)
            continuation=StickerContinue();_sticker_continue_event.add(continuation);_handlers.append(continuation)
        except Exception as exc:
            _sticker_continue_event=None;app.log('LDH PEGATINAS continuar no disponible: '+str(exc))
        try:sticker_follow_start(app)
        except Exception as exc:app.log('LDH PEGATINAS seguimiento no disponible: '+str(exc))
        # Context menu is an additive shortcut, not a global mouse hook.
        # Failure must never prevent the regular toolbar from loading.
        try:
            edit_def=_ui.commandDefinitions.addButtonDefinition(_STICKER_EDIT_ID,'Editar pegatina LDH','Editar texto, posicion, giro y escala',icon_folder('Stickers'))
            edit_created=Created('StickerEdit','Editar pegatina LDH');edit_def.commandCreated.add(edit_created);_handlers.append(edit_created)
            _sticker_menu_handler=StickerMenu();_ui.markingMenuDisplaying.add(_sticker_menu_handler);_handlers.append(_sticker_menu_handler)
        except Exception as exc:
            app.log('LDH PEGATINAS acceso contextual no disponible: '+str(exc))
    except Exception:
        error = traceback.format_exc()
        try:
            _cleanup()
        except Exception:
            error += '\nError de limpieza:\n' + traceback.format_exc()
        _ui.messageBox(error, 'LDHconnect ' + VERSION)

def stop(context):
    global _saw_event, _saw_next_doc, _saw_cleanup_phase
    _saw_next_doc=None; _saw_cleanup_phase=0
    for session in list(_saw_cleanup_queue):
        try: session.clear()
        except Exception: pass
    _saw_cleanup_queue.clear()
    try: adsk.core.Application.get().unregisterCustomEvent(_saw_reopen_id)
    except Exception: pass
    _saw_event=None
    try:
        _cleanup()
    except Exception:
        if _ui:
            _ui.messageBox(traceback.format_exc(), 'LDHconnect ' + VERSION)
