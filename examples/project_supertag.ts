type Node = {
  name: string;
  description?: string;
  supertags: [{
    /* project */
    id: 'YEcSg_hFHyYj'
  }];
  children: [
    {
      /* Area (Tanarian Brain) */
      type: 'field';
      attributeId: 'fiHeFG38qK4G';
      children: [{
        dataType: 'reference';
        id:
        | 'doyFEPMZozhD' /* Health */
        | 'oUNp_mOHxVE_' /* Career */
        | 'nJB_xIojhzz0' /* Household */
        | '3T6z2C213KIk' /* Family */
        | 'Z7hS1JrMK98S' /* Cooking */
        | '8m5ZiNoN1qdq' /* Social */
        | 'm9AnSEeNBsbq' /* Parenting */
        | 'KabtSEyuX79V' /* Financial */;
      }];
    },
    {
      /* Priority Project */
      type: 'field';
      attributeId: '7aXHVvWZqYx5';
      children: [{
        dataType: 'boolean';
        value: boolean;
      }];
    },
    {
      /* Serves Goal */
      type: 'field';
      attributeId: '5t6mR4ZA9WVX';
      children: [{
        dataType: 'reference';
        id:
        | 'J7vXaUSVVnqw' /* Sleep Better | 🎯 */
        | 'KT6Jop8x2yVx' /* Keep a tidy house | ♾️ */
        | 'mJghfNygkwls' /* Cook Dinner 5+ Nights/week | ♾️ */
        | 'idIg-HIsgPBd' /* Find a new job | 🎯 */
        | 'gs_nSIMlhk-i' /* Start a Journaling Habit | 🎯 */
        | 'yiMT1O5zgdrj' /* Improve Personal Hygiene | 🎯 */
        | 'jWHs76RGY8h1' /* Start a GTD Habit in Tana | 🎯 */;
      }];
    },
    {
      /* Project Status */
      type: 'field';
      attributeId: '4WAC4s9LJKUz';
      children: [{
        dataType: 'reference';
        id:
        | 'Ak0Kx_MICMUu' /* In Backlog */
        | 'qj93AfqZxoyX' /* In Progress */
        | 'jogqfFTYyXCd' /* In Progress, Priority */
        | 'KY1wIxb54Tz8' /* Delayed */
        | 'SpzseTo5o3Sn' /* Done */
        | 'tigKma6Hy69j' /* Dropped */
        | '7_jfxbb9xSZt' /* Someday/Maybe */
        | '6YFlBlzOZZwo' /* Standing Project */
        | 'j4-Sp42CxFxo' /* Paused */
        | 'ffiB2Hgnq0p1' /* Parent Project */
        | 'jixDViHxY1RE' /* Outsourced */;
      }];
    },
    {
      /* Subproject Of */
      type: 'field';
      attributeId: 'NsV3Xnn7-eOJ';
      children: Node[];
    },
    {
      /* Due date */
      type: 'field';
      attributeId: 'SYS_A61';
      children: [{
        dataType: 'date';
        name: string;
      }];
    },
    {
      /* Next Actions */
      type: 'field';
      attributeId: 'm9N3pUxdEibI';
      children: Node[];
    },
  ];
};
